# Heart 心率记录器

通过蓝牙接收手环或手表广播的心率，在 Windows 桌面查看心率曲线，也可通过 OBS 浏览器来源显示当前、最高和最低心率。

![实时心率界面，顶部显示当前、最高和最低心率，下方展示心率曲线](README/image-20241016164649410.png)

本文沿用原版截图。v1.2.0 改用 WebView2，曲线样式与截图略有差异。

## 下载与运行

从 [v1.2.0 发布页](https://github.com/xiaoliu66/Heart/releases/tag/v1.2.0) 选择一种 Windows x64 版本。两个版本均无需安装 Python，使用系统的 [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)。缺少运行时时请按启动提示安装。

| 文件 | 使用方式 |
|---|---|
| `heart.7z` | 完整解压，双击 `heart/heart.exe`，保留同级 `_internal` 目录。 |
| `heart-setup.exe` | 选择当前用户有写入权限的独立目录，安装完成后使用桌面快捷方式。可从 Windows 应用列表卸载。 |

两个版本共用 `%LOCALAPPDATA%\Heart-WebView2` 下的配置及浏览器缓存。卸载会保留这些数据。请避免同时运行两份程序。

## 使用教程

### 1. 开启心率广播

打开电脑蓝牙，戴好支持蓝牙心率广播的手环或手表，在设备上开启 **心率广播**。如果手环能显示心率，但电脑搜不到它，请先确认广播功能已开启。下图以华为手环 8 为例。

### 2. 搜索并连接设备

1. 点击左侧的 **连接设备**，再点击 **搜索蓝牙设备**，等待几秒钟。
2. 在“蓝牙名称”一列找到自己的设备。图中的手环显示为 `HUAWEI Band HR-191`。
3. 勾选该行左侧的复选框，每次只选一台设备，然后点击 **连接**。

![连接设备页面，列表中显示华为手环 HUAWEI Band HR-191](README/image-20241016164606647.png)

### 3. 查看实时心率

连接成功后，点击左侧的 **实时心率**。以页首截图为例，从左到右的三个数字分别表示当前心率 **94**、本次连接的最高心率 **97** 和最低心率 **90**，单位为次/分。下方曲线显示最近最多 600 个数据点。

如需更换设备，回到 **连接设备**，点击 **断开**，再选择另一台设备连接。使用自定义心率特征 UUID 时，在 **设置** 中修改并点击 **保存设置**，重新连接后生效。

### 4. 在 OBS 直播画面中显示心率

1. 在 Heart 左侧点击 **OBS插件**，保留默认端口 `8888`，点击 **启动服务**。
2. 点击 **点我复制**，复制页面上的地址。默认地址为 `http://localhost:8888`。
3. 在同一台电脑上打开 OBS，选中直播场景，在 **来源** 面板点击 **+**，选择 **浏览器**。
4. 新建名为“心率”的来源，把刚才复制的地址粘贴到 URL 栏，点击 **确定**，然后在预览画面中调整位置。
5. 直播期间保持 Heart 运行并连接手环。直播结束后，可回到 **OBS插件** 点击 **停止服务**。

![OBS 插件页面，显示端口号、浏览器来源地址、复制和启动服务按钮](README/image-20241016164720614.png)

如果 OBS 没有显示心率，先在本机浏览器打开复制的地址。若网页端口已被占用，可改用 8001–65535 范围内的空闲端口，重新启动服务并更新 OBS 中的 URL。心率数据另用本机端口 `8000`，请确保该端口也可用。

## 软件架构

- **桌面界面**使用 pywebview 加载 WebView2，前端由 Vue、Element UI 和 ECharts 构成。
- **蓝牙连接**由 Python 的 Bleak 库负责，接收设备发送的心率数据。
- **OBS 显示**由 FastAPI 提供本地网页，通过 WebSocket 更新当前、最高和最低心率。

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

<details>
<summary>旧版 PyQt5 开发调试与打包（仅适用于 1.1.0）</summary>

旧版使用 Qt WebEngine 加载页面，通过 QWebChannel 与 Python 通信。在 PyCharm 的运行配置中，给 `heart.py` 添加参数 `--remote-debugging-port=8123`，也可以在旧版项目目录下执行：

```powershell
python heart.py --remote-debugging-port=8123
```

启动后，在本机浏览器访问 `http://localhost:8123`，选择页面查看 JavaScript 日志。

![旧版 PyCharm 运行配置中填写远程调试端口的位置](README/image-20241016165626114.png)

旧版使用 cx_Freeze。执行 `python setup.py build` 生成免安装目录，或执行 `python setup.py bdist_msi` 生成 MSI 安装包。若遇到页面空白、依赖版本冲突或中文路径下找不到 QtWebEngineProcess.exe，请参阅[旧版完整说明及版本调试记录](https://github.com/xiaoliu66/Heart/blob/1.1.0/README.md)。

</details>





