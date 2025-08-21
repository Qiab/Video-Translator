# Video Translator (视频翻译工具)

这是一个基于 PyQt5、Faster-Whisper 和 DeepL API 构建的桌面应用程序，可以为视频文件自动生成和显示翻译字幕。

## ✨ 功能特性

- **图形用户界面**: 提供一个包含视频播放器、播放控件和实时字幕显示的友好界面。
- **自动语音识别**: 使用 `faster-whisper` 模型将视频中的音频高速、准确地转录为文本。
- **高质量翻译**: 集成 DeepL API，提供高质量的机器翻译结果（默认翻译至中文）。
- **智能缓存**: 自动缓存已处理视频的音频和字幕文件，再次打开相同视频时可秒速加载，无需重新处理。
- **丰富的播放控件**: 支持播放/暂停、拖动进度条、调节音量和倍速播放。

## 🚀 安装与配置

1.  **克隆仓库**

    ```bash
    git clone <你的仓库URL>
    cd video-translator
    ```

2.  **安装 FFmpeg**

    此工具依赖 `ffmpeg` 来提取音频。请确保你的系统已经安装了 `ffmpeg`，并将其添加到了系统环境变量 `PATH` 中。

    -   Windows 用户可以参考 [ffmpeg-windows-build-helpers](https://github.com/m-ab-s/media-autobuild_suite) 进行安装。
    -   macOS 用户可以使用 Homebrew: `brew install ffmpeg`

3.  **配置 DeepL API Key**

    在项目根目录下创建一个名为 `deepl_api_key.txt` 的文件，并将你的 DeepL API 密钥粘贴进去。文件内容应仅包含密钥本身。

    *注意：此文件已被 `.gitignore` 忽略，不会上传到你的仓库中。*

4.  **安装 Python 依赖**

    建议在虚拟环境中安装依赖包。

    ```bash
    pip install -r requirements.txt
    ```

## 🎬 如何使用

直接运行主程序即可启动应用：

```bash
python main.py
```

启动后，通过顶部菜单栏的 “文件” -> “打开视频文件...” 选择一个视频。程序会自动开始处理（首次加载需要一些时间），处理完成后将自动播放并显示翻译字幕。

## 🛠️ 主要依赖

- [PyQt5](https://pypi.org/project/PyQt5/): 用于构建图形用户界面。
- [faster-whisper](https://github.com/guillaumekln/faster-whisper): OpenAI Whisper 模型的高效实现，用于语音转录。
- [deepl-python](https://github.com/DeepLcom/deepl-python): DeepL API 的官方 Python 客户端。
- [ffmpeg-python](https://github.com/kkroening/ffmpeg-python): FFmpeg 的 Python 封装。
