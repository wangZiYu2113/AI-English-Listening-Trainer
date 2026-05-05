# XingHuo Creaper — 音频爬取 & 语音转写工具

自动爬取网页音频文件，并用 OpenAI Whisper 模型将其转写为带句子级时间戳的文本，为后续构建精确到句子的音频播放器（文本滚动高亮）提供数据基础。

---

## 项目结构

```
XingHuo_Creaper/
├── src/
│   ├── __init__.py          # 模块入口
│   ├── main.py              # 爬虫入口：启动音频爬取
│   ├── downloader.py        # 爬虫核心：Selenium 抓取 + 音频下载
│   └── transcriber.py       # 转写核心：Whisper 推理 + 句子级时间戳
├── downloads/               # 爬取的音频文件（mp3 / m4a）
├── transcripts/             # 转写结果 JSON（每个音频对应一个）
├── logs/
│   └── crawler.log          # 爬虫运行日志
├── whisper.md               # Whisper 说明文档
├── requirements.txt         # Python 依赖
└── README.md
```

## 工作流

```
网页音频 → [downloader.py] → downloads/*.mp3 → [transcriber.py] → transcripts/*.json → [播放器（待开发）]
```

## 环境要求

- Python ≥ 3.8
- NVIDIA GPU（推荐，转写加速）或 CPU（可用但慢）
- ffmpeg（音频处理）

## 安装

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 安装 ffmpeg

```bash
# Windows (Chocolatey)
choco install ffmpeg

# Windows (Scoop)
scoop install ffmpeg

# Ubuntu / Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg
```

### 3. 配置 Whisper 模型缓存（可选）

Whisper 模型权重约 1.5 GB，默认下载到 C 盘用户目录。可通过环境变量指定到其他盘：

```bash
setx WHISPER_CACHE_DIR "D:\whisper_cache"
```

---

## 使用方法

### 1. 爬取音频

从目标网站自动抓取音频文件：

```bash
python src/main.py
```

默认目标 URL 在 `src/main.py` 中配置，下载到 `downloads/` 目录。

### 2. 转写音频

将下载的音频文件转写为带时间戳的文本：

```bash
# 转写所有未处理的音频
python -m src.transcriber

# 指定模型（默认 turbo，可选 tiny/base/small/medium/large）
python -m src.transcriber large

# 只转写包含关键词的文件
python -m src.transcriber 0wZ0a
```

**模型选择参考：**

| 模型 | 参数 | 推荐显存 | 速度（相对 large） | 适用场景 |
|------|------|----------|-------------------|----------|
| tiny | 39M | ~1 GB | ~10x | 快速测试 |
| base | 74M | ~1 GB | ~7x | 简单录音 |
| small | 244M | ~2 GB | ~4x | 日常使用 |
| medium | 769M | ~5 GB | ~2x | 较高精度 |
| large | 1550M | ~10 GB | 1x | 最高精度 |
| turbo | 809M | ~6 GB | ~8x | **推荐，速度和精度均衡** |

## 转写输出格式

每个音频对应一个 JSON 文件，格式如下：

```json
{
  "file": "audio.mp3",
  "text": "完整转写文本...",
  "language": "zh",
  "sentences": [
    { "text": "第一句文本", "start": 1.22, "end": 5.50 },
    { "text": "第二句文本", "start": 5.50, "end": 10.30 }
  ]
}
```

| 字段 | 含义 |
|------|------|
| `file` | 源音频文件名 |
| `text` | 完整转写文本 |
| `language` | 检测到的语言 |
| `sentences[]` | 句子列表 |
| `sentences[].text` | 单句文本 |
| `sentences[].start` | 句子开始时间（秒） |
| `sentences[].end` | 句子结束时间（秒） |

`sentences` 数组中的时间戳精确到百分秒（0.01s），可用于驱动文本滚动高亮播放器。

## 模块说明

### downloader.py — 音频爬虫

- 使用 Selenium 加载目标网页，监听网络请求中的音频 URL
- 支持 MP3、WAV、M4A、OGG、FLAC、AAC 格式
- 自动跳过已下载的文件
- 请求限速（默认 1 秒间隔）
- 日志记录到 `logs/crawler.log`

### transcriber.py — 语音转写

- 基于 OpenAI Whisper（turbo 模型），完全本地运行，无需联网
- 使用 `word_timestamps=True` 获取词级时间戳
- 按标点符号（`。！？：；.!?:;`）将单词分组为句子
- 模型只加载一次，批量处理所有音频
- 自动跳过已转写的文件（断点续跑）

## 当前状态

- ✅ 爬虫：已完成，可爬取网页音频
- ✅ 转写：已完成，46 个音频全部转写为带句子级时间戳的 JSON
- ⏳ 播放器：待开发（精确到句子的播放器 + 文本滚动高亮）

## 技术栈

- **Python 3.12**
- **OpenAI Whisper** — 语音识别模型
- **Selenium** — 网页自动化爬取
- **PyTorch** — 深度学习推理后端
- **ffmpeg** — 音频编解码
