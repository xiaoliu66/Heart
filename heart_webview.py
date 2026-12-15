"""Windows WebView2 heart monitor. Run with --smoke-test for simulated data."""
import argparse
import sys
import ctypes
import asyncio
import json
import os
from pathlib import Path
import socket
import threading
import uuid

if getattr(sys, 'frozen', False) and sys.stderr is None:
    log_dir = Path(os.environ['LOCALAPPDATA']) / 'Heart-WebView2'
    log_dir.mkdir(exist_ok=True)
    sys.stdout = sys.stderr = (log_dir / 'startup.log').open('w', encoding='utf8', buffering=1)

from bleak import BleakClient, BleakScanner
import bottle
import uvicorn
import webview
import websockets

ROOT = Path(__file__).resolve().parent
HOME = Path(os.environ['LOCALAPPDATA']) / 'Heart-WebView2'
DEFAULT = json.loads((ROOT / 'web/setting.json').read_text(encoding='utf8'))
HR = '0000180d-0000-1000-8000-00805f9b34fb'


def read_bpm(data):
    if len(data) < 2:
        return None
    end = 3 if data[0] & 1 else 2
    if len(data) >= end:
        return int.from_bytes(data[1:end], 'little')


class Monitor:
    def __init__(self):
        self.devices = {}
        self.client = self.ws = self.server = self.task = None
        self.lock = asyncio.Lock()
        self.reset()

    def reset(self):
        self.count = 0
        self.stats = dict(value=0, maxValue=0, minValue=0)

    def sample(self, data):
        bpm = read_bpm(data)
        if bpm is None:
            return
        self.stats = dict(value=bpm, maxValue=max(self.stats['maxValue'], bpm),
                          minValue=min(self.stats['minValue'], bpm) if self.count else bpm)
        self.count += 1

    async def scan(self):
        found = await BleakScanner.discover(timeout=5, return_adv=True)
        self.devices = {k: d for k, (d, _) in found.items()}
        rows = [dict(address=k, name=a.local_name or d.name or '未知设备',
                     heart=HR in a.service_uuids) for k, (d, a) in found.items()]
        return sorted(rows, key=lambda row: not row['heart'])

    async def connect(self, address, characteristic):
        if address not in self.devices:
            raise ValueError('请重新搜索设备')
        await self.disconnect()

        def dropped(client):
            if self.client is client:
                self.client = None
                self.reset()

        client = BleakClient(self.devices[address], disconnected_callback=dropped, timeout=12)
        self.client = client
        try:
            await client.connect()
            await client.start_notify(characteristic,
                                      lambda _, data: self.sample(data) if self.client is client else None)
            if not client.is_connected:
                raise ConnectionError('设备已断开')
        except BaseException:
            await self.disconnect()
            raise

    async def disconnect(self):
        client, self.client = self.client, None
        self.reset()
        if client:
            await client.disconnect()

    async def stream(self, ws):
        try:
            await ws.recv()
            while True:
                await ws.send(json.dumps(self.stats))
                await asyncio.sleep(.5)
        except websockets.ConnectionClosed:
            pass

    async def start_obs(self, port):
        import fastApi
        if self.server:
            raise ValueError('请先停止现有服务')
        if not 8001 <= port <= 65535:
            raise ValueError('端口范围为 8001–65535')
        sock = socket.socket()
        try:
            sock.bind(('127.0.0.1', port))
            self.ws = await websockets.serve(self.stream, '127.0.0.1', 8000,
                                             origins=[f'http://localhost:{port}', f'http://127.0.0.1:{port}', None],
                                             close_timeout=1)
            self.server = uvicorn.Server(uvicorn.Config(fastApi.app, ws='none', log_level='warning'))
            self.task = asyncio.create_task(self.server.serve(sockets=[sock]))
            while not self.server.started:
                if self.task.done():
                    await self.task
                    raise RuntimeError('OBS 服务启动失败')
                await asyncio.sleep(.05)
        except BaseException:
            await self.stop_obs()
            sock.close()
            raise

    async def stop_obs(self):
        if self.ws:
            self.ws.close()
            await self.ws.wait_closed()
            self.ws = None
        if self.server:
            self.server.should_exit = True
            await self.task
            self.server = self.task = None

    async def dispatch(self, action, args):
        if action == 'state':
            return dict(**self.stats, count=self.count, connected=self.client is not None,
                        obs=self.server is not None)
        actions = {'scan': self.scan, 'connect': self.connect, 'disconnect': self.disconnect,
                   'start': self.start_obs, 'stop': self.stop_obs}
        async with self.lock:
            return await asyncio.wait_for(actions[action](*args), 30)

    async def close(self):
        async with self.lock:
            try:
                await self.disconnect()
            finally:
                await self.stop_obs()


class Api:
    def __init__(self, loop, monitor):
        self._loop = loop
        self._monitor = monitor
        self._path = HOME / 'settings.json'

    def request(self, action, args):
        try:
            future = asyncio.run_coroutine_threadsafe(self._monitor.dispatch(action, args), self._loop)
            return {'data': future.result()}
        except Exception as exc:
            print(action, repr(exc), flush=True)
            return {'error': str(exc) or type(exc).__name__}

    def settings(self, change):
        if change is None and self._path.exists():
            return json.loads(self._path.read_text(encoding='utf8'))
        config = {'uuid': DEFAULT['default']['uuid'], 'port': DEFAULT['port']}
        if change:
            config['uuid'] = str(uuid.UUID(change['uuid'].strip()))
            config['port'] = int(change['port'])
            if not 8001 <= config['port'] <= 65535:
                raise ValueError('端口范围为 8001–65535')
        if change is not None:
            tmp = self._path.with_suffix('.tmp')
            tmp.write_text(json.dumps(config), encoding='utf8')
            tmp.replace(self._path)
        return config


def desktop():
    site = bottle.Bottle()

    @site.get('/')
    def page():
        return bottle.static_file('webview.html', root=str(ROOT / 'web'))

    @site.get('/static/<name:path>')
    def asset(name):
        return bottle.static_file(name, root=str(ROOT / 'static'))

    return site

def main():
    if getattr(sys, 'frozen', False):
        loader = ctypes.WinDLL(str(ROOT / 'webview/lib/runtimes/win-x64/native/WebView2Loader.dll'))
        version = ctypes.c_void_p()
        if loader.GetAvailableCoreWebView2BrowserVersionString(None, ctypes.byref(version)) != 0:
            if ctypes.windll.user32.MessageBoxW(None, '未找到 WebView2 运行时，是否打开微软下载页？安装后请重新启动。', '心率记录器', 0x34) == 6:
                os.startfile('https://developer.microsoft.com/microsoft-edge/webview2/')
            return 1
        ctypes.windll.ole32.CoTaskMemFree(version)
    parser = argparse.ArgumentParser()
    tests = parser.add_mutually_exclusive_group()
    tests.add_argument('--smoke-test', action='store_true')
    tests.add_argument('--test-band', metavar='NAME')
    args = parser.parse_args()
    testing = args.smoke_test or args.test_band
    os.chdir(ROOT)
    HOME.mkdir(exist_ok=True)
    loop = asyncio.new_event_loop()
    worker = threading.Thread(target=loop.run_forever, daemon=True)
    worker.start()
    monitor = Monitor()
    api = Api(loop, monitor)
    window = webview.create_window('心率记录器 · WebView2', desktop(), js_api=api,
                                   width=1200, height=800, confirm_close=not testing)
    passed = False

    def verify():
        nonlocal passed
        from test_webview import verify_window
        try:
            verify_window(window, loop, monitor, args.test_band)
            passed = True
        finally:
            window.destroy()

    try:
        webview.start(verify if testing else None, gui='edgechromium',
                      private_mode=False, storage_path=str(HOME / 'Profile'))
    finally:
        try:
            asyncio.run_coroutine_threadsafe(monitor.close(), loop).result(40)
        finally:
            loop.call_soon_threadsafe(loop.stop)
            worker.join()
            loop.close()
    return int(bool(testing) and not passed)


if __name__ == '__main__':
    raise SystemExit(main())
