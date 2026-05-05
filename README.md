# AI English Listening Trainer

CET-4 英语听力训练工具，包含音频爬取、语音转写和同步播放器。

## 分支说明

| 分支 | 内容 | 说明 |
|------|------|------|
| `main` | Python 爬虫 + Whisper 转写 | 爬取音频并生成句子级时间戳 JSON |
| `player` | HTML/JS 前端播放器 | 即开即用的听力同步播放器 |

---

## player 分支 — 听力同步播放器

选定录音 → 点击播放 → 文本自动滚动高亮。

### 使用

双击 `index.html` 即可打开（无需服务器）。

- **内置列表**：左侧播放列表预置所有 CET-4 听力录音，点击即听
- **本地文件**：也可通过底部按钮加载自己的音频 + JSON 文本

### 项目结构

```
├── index.html                  # 主页面
├── playlist.js                 # 播放列表（由脚本生成）
├── audio/                      # 音频文件（.mp3 / .m4a）
│   ├── cet4-01-16th-century-castle-scotland.mp3
│   └── ...
├── transcripts/                # 时间标记文本（.json）
│   ├── cet4-01-16th-century-castle-scotland.json
│   └── ...
└── scripts/
    └── generate-playlist.js    # 扫描 transcripts/ 重新生成 playlist.js
```

### 命名规则

文件按 `cet4-NN-内容简述` 格式命名：
- `NN` — 两位数字编号
- `内容简述` — 根据第一条新闻/对话提取的关键词

### 添加新录音

1. 将 `.mp3` 放入 `audio/`，对应的 `.json` 放入 `transcripts/`
2. 运行 `node scripts/generate-playlist.js`
3. 刷新页面即可看到新条目

JSON 格式：

```json
{
  "file": "filename.mp3",
  "sentences": [
    { "text": "...", "start": 0.0, "end": 3.5 },
    { "text": "...", "start": 3.5, "end": 7.2 }
  ]
}
```

---

> 由 [XingHuo Creaper](https://github.com/wangZiYu2113/AI-English-Listening-Trainer) (`main` 分支) 生成数据，前端播放器 (`player` 分支) 呈现。
