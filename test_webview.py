"""Integration checks for heart_webview.py, invoked only with explicit test flags."""
import asyncio
import json
import time
import urllib.request

import websockets


async def obs_sample():
    async with websockets.connect('ws://127.0.0.1:8000', origin='http://localhost:8888') as ws:
        await ws.send('Hello,WebSocketServer!')
        return json.loads(await ws.recv())


def verify_window(window, loop, monitor, band):
    js = window.evaluate_js

    def wait(expr, seconds=15):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if js(expr):
                return
            time.sleep(.15)
        raise RuntimeError(expr + ' ' + str(js("document.body.innerText.slice(-300)")))

    assert window.events.loaded.wait(20)
    wait("!!window.ready && !!window.chrome.webview")
    js("app.form.port=8888; app.startServer(); true")
    wait("app.obs")
    with urllib.request.urlopen('http://127.0.0.1:8888/', timeout=5) as page:
        assert b'ws://localhost:8000' in page.read()
    print('OBS HTTP OK', flush=True)
    if band:
        js("app.handleSearch(); true")
        wait("!app.searchLoading")
        candidates = [d for d in js("app.tableData") if d['heart'] and d['name'] == band]
        assert len(candidates) == 1, 'Expected exactly one matching heart band'
        js("app.multipleSelection=" + json.dumps(candidates) + "; app.handleConnect(); true")
        wait("!app.connectLoading", 32)
        assert js("app.connected"), 'Bluetooth connection failed'
    js("document.querySelectorAll('.el-tabs__item')[1].click(); true")
    time.sleep(.6)
    if not band:
        for bpm in (72, 76, 73):
            loop.call_soon_threadsafe(monitor.sample, bytes([6, bpm]))
            time.sleep(.55)
    wait("app.count>=3 && !!chart && chart.getWidth()>0", 25)
    for _ in range(6):
        sample = asyncio.run_coroutine_threadsafe(obs_sample(), loop).result(6)
        ui = js("[app.heartNum,app.minHeartNum,app.maxHeartNum,chart.getOption().series[0].data.slice(-1)[0]]")
        if ui == [sample['value'],sample['minValue'],sample['maxValue'],sample['value']] and ui[0]>0:
            break
        time.sleep(.3)
    else:
        raise RuntimeError('OBS and desktop mismatch')
    print('PASS', band or 'simulation', sample, flush=True)
    if not band:
        assert js("document.title") == 'heart'
        for mode in ('small', 'maximized', 'restored'):
            if mode == 'small':
                window.resize(900, 600)
            elif mode == 'maximized':
                window.maximize()
            else:
                window.restore()
                js("document.querySelectorAll('.el-tabs__item')[0].click(); true")
                time.sleep(.2)
                js("document.querySelectorAll('.el-tabs__item')[1].click(); true")
            time.sleep(.65)
            wait("chart.getHeight()>0 && chart.getHeight()===app.$refs.chart.clientHeight")
            height, gap, axis = js("""
                (() => {
                    const rect = app.$refs.chart.getBoundingClientRect()
                    const zero = chart.convertToPixel({yAxisIndex:0},0)
                    return [innerHeight, innerHeight-rect.bottom, rect.height-zero]
                })()
            """)
            print('Layout', mode, height, gap, axis, flush=True)
            assert 0 <= gap <= 45 and 20 <= axis <= 45, (mode, gap, axis)
    js("app.stopConnect(); app.stopServer(); true")
    wait("!app.connected && !app.obs && !app.stopConnectLoading && !app.stopServerLoading")
