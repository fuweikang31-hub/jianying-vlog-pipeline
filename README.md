# jianying-vlog-pipeline ⚡

剪映（JianYing Pro 11.9）生活流 vlog 自动化剪辑流水线 —— 一个 WorkBuddy AI Agent Skill。

从两个完整实战项目（4K 探店视频、生活流 vlog）沉淀而来，所有参数均为实测标定值。

## 流水线

```
素材扫描 → ASR 词级听写 → 字幕逐句对齐 → 生成剪映草稿 → 封面/片头字卡烧图 → 用户验收
```

| 脚本 | 用途 |
|---|---|
| `scripts/asr_extract.py` | 视频抽 16k 音频 + faster-whisper 词级时间戳 → JSON |
| `scripts/sub_align.py` | 台词→字级时间戳 difflib 逐句对齐（长静音切块 / 短间隙并块 / 防重叠起点算法） |
| `scripts/gen_draft_template.py` | pyJianYingDraft 草稿骨架：双语字幕双轨 + 时间线牌独立轨 + 片头字卡 + 封面落地 |
| `scripts/make_cover_card.py` | PIL 烧图：红黄描边粗圆大字封面 + 电影感片头字卡 |

## 核心结论（踩坑换来的）

- **字幕必须 ASR 词级对齐**，按字数均分会漂移数秒；起点、时长必须分开两轮算，否则出现 0.06s 级重叠
- **短停顿不剪**：全剪掉整片顿挫有卡顿感，切点只落在句间静音；同机位交替缩放弃用
- **片头大标题烧图，不要用剪映文字渲染**（字号 11 仍显小且廉价）；VideoMaterial 支持 jpg 图片段
- **沙箱/AI 工具拉起的剪映会被静默杀死**，验收必须用户手动打开
- 单文本框混两种字号会被剪映拉成画面两端 → 双语字幕必须两条独立文本轨
- TextBackground 在 11.9 渲染崩溃；云音乐素材写草稿不落地（BGM 留空轨让用户自选）
- FilterSegment/EffectSegment 素材需手动登记进 `script.materials`，否则草稿损坏
- BGM 严禁程序合成 —— 封面 + 片头 + 正片 + 字幕 + BGM 五件套缺一不算交付

## 安装（WorkBuddy）

把整个文件夹放到 `~/.workbuddy/skills/jianying-vlog-pipeline/`，重启会话即可自动触发。

## 环境要求

- 剪映专业版 11.9 + Python（pyJianYingDraft / imageio-ffmpeg / Pillow / faster-whisper）
- Windows（草稿路径、字体路径按本机实际调整）

## License

MIT
