# RealESRGAN GUI

基于 [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN)（ncnn-vulkan）的 Windows 图形界面，支持单图放大、GIF / 动画 WebP 逐帧放大和文件夹批量处理。

## 功能

- 单图、GIF、动画 WebP、文件夹批量放大
- 模型：`realesrgan-x4plus`、`realesrgan-x4plus-anime`、`realesr-animevideov3-x2 / x3 / x4`，以及「不放大（仅转换格式）」
- 输出格式：原格式 / PNG / JPG / WEBP / GIF
- 暂停 / 继续
- 可直接把文件或文件夹拖进窗口
- 可选 GPU、TTA 模式、分块大小
- 外观：跟随系统 / 浅色 / 深色
- 界面语言：简体中文 / English
- 完成后自动打开输出目录

## 下载

从 [Releases](https://github.com/RikkaNotFound/RealESRGAN-GUI/releases) 下载 `RealESRGAN-GUI-windows-v1.0.0.zip`：

1. 解压到任意目录
2. 双击 `RealESRGAN-GUI.exe`

压缩包已包含推理引擎（`realesrgan-ncnn-vulkan.exe`）和 5 个官方模型，**无需安装 Python**。
需要支持 Vulkan 的显卡（NVIDIA / AMD / Intel）。

也可以单独下载[模型包](https://github.com/RikkaNotFound/RealESRGAN-GUI/releases/tag/models)。

## 使用

1. 选择输入文件（或文件夹）；也可以直接把文件拖进窗口
2. （可选）选择输出目录 —— 不选时见下方「默认输出路径」
3. 选择模型与输出格式
4. 点「开始」

`不放大（仅转换格式）`：不调用推理引擎，只用 Pillow 做格式转换。

### 默认输出路径

没有选择「输出」目录时：

- **单图 / 动图**：结果写在输入文件所在目录；文件名带模型名前缀，如 `realesrgan-x4plus-x原文件名.png`
- **文件夹批量**：在输入文件夹所在目录新建一个子文件夹（如 `realesrgan-x4plus-x原文件夹名\`），结果放在里面

选择了输出目录时：单图直接写入该目录；批量仍会在该目录下新建上述子文件夹。

## 模型

| 模型 | 倍率 | 适合 |
|---|---|---|
| `realesrgan-x4plus` | 4× | 照片等通用图片 |
| `realesrgan-x4plus-anime` | 4× | 动漫插画（体积较小） |
| `realesr-animevideov3-x2` | 2× | 动漫视频、动画帧 |
| `realesr-animevideov3-x3` | 3× | 同上 |
| `realesr-animevideov3-x4` | 4× | 同上 |

自定义模型：把同名的 `.param` + `.bin` 放进 `models` 文件夹，重启程序后会出现在模型下拉框里。
模型名里带倍率标识（如 `-x4`、`4x-`、`_x4`）才能自动识别放大倍率。

## 输出格式说明

| 输入 | 输出 | 结果 |
|---|---|---|
| 静态图 | PNG / JPG / WEBP | 放大后的静态图 |
| 静态图 | GIF | 单帧 GIF |
| 动画 GIF / WEBP | GIF / WEBP | 逐帧放大，保留帧时长与循环 |
| 动画 GIF / WEBP | PNG / JPG | 只取第一帧 |

批量放大时「原格式」按 PNG 输出；「不放大」批量时保留每个文件各自的扩展名。

## 设置

| 项目 | 说明 |
|---|---|
| GPU | 自动，或指定某块显卡 |
| TTA 模式 | 画质优先，速度约慢 2~4 倍；默认关闭 |
| 分块大小 | `-t` 参数；显存不足时可调小，默认自动 |
| 外观 | 跟随系统 / 浅色 / 深色 |
| 语言 | 简体中文 / English |
| 完成后打开输出目录 | 默认关闭 |

## 从源码运行

需要 Python 3.10 以上（开发环境为 3.14）：

```powershell
pip install customtkinter pillow psutil tkinterdnd2 ctkmessagebox3
python main.py
```

另外需要在项目根目录放置：

- `realesrgan-ncnn-vulkan.exe`（[realesrgan-ncnn-vulkan](https://github.com/nihui/realesrgan-ncnn-vulkan)）
- `models\` 文件夹（`*.param` + `*.bin`，可来自 [Real-ESRGAN v0.2.5.0 的 ncnn-vulkan 发布包](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0)）

## Windows 打包

在安装上述依赖的 Python 环境中运行：

```powershell
python -m pip install pyinstaller
.\build.cmd
```

脚本将 `assets/butterfly.ico` 嵌入 EXE，并将窗口图标、关于页 Logo 和语言文件一并打包。将上面的推理引擎和 `models` 文件夹复制到 `dist\RealESRGAN-GUI\`，与 `RealESRGAN-GUI.exe` 放在一起。

## 致谢

- [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) — 算法与模型，xinntao（BSD-3-Clause）
- [realesrgan-ncnn-vulkan](https://github.com/nihui/realesrgan-ncnn-vulkan) — ncnn 推理引擎，nihui
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) · Pillow · psutil · tkinterdnd2 · ctkmessagebox3

## 许可证

本项目代码采用 MIT License。

模型、推理引擎等第三方组件归原作者所有，遵循各自的许可证。
