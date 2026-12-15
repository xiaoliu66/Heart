# Heart 心率记录器

通过蓝牙接收手环或手表广播的心率，在 Windows 桌面查看心率曲线，也可通过 OBS 浏览器来源显示当前、最高和最低心率。

## 下载与运行

从 [v1.2.0 发布页](https://github.com/xiaoliu66/Heart/releases/tag/v1.2.0) 选择一种 Windows x64 版本。两个版本均无需安装 Python，使用系统的 [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)。缺少运行时时请按启动提示安装。

| 文件 | 使用方式 |
|---|---|
| `heart.7z` | 完整解压，双击 `heart/heart.exe`，保留同级 `_internal` 目录。 |
| `heart-setup.exe` | 选择当前用户有写入权限的独立目录，安装完成后使用桌面快捷方式。可从 Windows 应用列表卸载。 |

两个版本共用 `%LOCALAPPDATA%\Heart-WebView2` 下的配置及浏览器缓存。卸载会保留这些数据。请避免同时运行两份程序。

## 连接手环和 OBS

1. 打开电脑蓝牙和手环的心率广播。在“连接设备”中搜索，勾选一个设备并连接。
2. 打开“实时心率”查看数据。图表最多保留最近 600 个点。
3. 在“OBS插件”中启动服务，把显示的网址复制到 OBS 浏览器来源。默认地址为 `http://localhost:8888`。网页端口可选 8001–65535，另需本机 8000 端口传输心率数据。
4. 如需自定义心率特征 UUID，在“设置”中保存并重新连接。

## 开发与打包

`master` 使用 pywebview 和 WebView2。[pyqt5 分支](https://github.com/xiaoliu66/Heart/tree/pyqt5) 保留旧版源码、依赖及 cx_Freeze 打包方式，对应标签 `1.1.0`。

使用 Windows x64、Python 3.12 和 NSIS 3。确保能运行 makensis，或将 NSIS 安装到默认位置。以下命令在项目根目录的 PowerShell 中执行。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-webview-build.txt
.\.venv\Scripts\python.exe heart_webview.py --smoke-test
.\.venv\Scripts\python.exe heart_webview.py
.\.venv\Scripts\python.exe build_webview.py
```

关闭运行中的 Heart 后再构建。构建脚本会重新生成 `dist-webview/heart`，校验压缩包内文件，并从临时目录运行模拟心率和 OBS 测试。最终文件为 `dist-webview/heart.7z` 和 `dist-webview/heart-setup.exe`。仅运行源码可使用 `requirements-webview.txt`。

真机联测可执行 `heart_webview.py --test-band "设备广播名称"`，测试结束后自动断开。





