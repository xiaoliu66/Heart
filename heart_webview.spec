from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules, collect_dynamic_libs

assets = [
    'web/webview.html', 'web/setting.json', 'templates/index.html',
    'static/style.css', 'static/js/heart_webview.js', 'static/js/vue.js',
    'static/js/echarts.js', 'static/js/axios.js', 'static/js/moment.js',
    'static/element-ui/lib/index.js', 'static/element-ui/lib/theme-chalk/index.css',
    'static/element-ui/lib/theme-chalk/fonts/element-icons.ttf',
    'static/element-ui/lib/theme-chalk/fonts/element-icons.woff',
]
a = Analysis(['heart_webview.py'],
    datas=[(name, str(Path(name).parent)) for name in assets],
    binaries=collect_dynamic_libs('winrt'),
    hiddenimports=collect_submodules('uvicorn') + collect_submodules('winrt') +
                  ['webview.platforms.winforms', 'webview.platforms.edgechromium', 'clr', '_cffi_backend'],
    excludes=['tkinter','PyQt5','PyQt6','PySide6','IPython','py7zr','pytest','numpy','matplotlib'])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='heart',
          icon='static/heart.ico', console=False, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, name='heart', upx=False)
