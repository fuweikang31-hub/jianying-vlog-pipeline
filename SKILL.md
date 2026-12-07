---
name: jianying-vlog-pipeline
description: 生活流 vlog 剪映自动化全流程流水线：素材扫描 → faster-whisper ASR 词级听写 → difflib 字幕逐句对齐 → pyJianYingDraft 生成剪映草稿（双语字幕/时间线牌/片头字卡）→ PIL 烧制封面与片头字卡 → 交用户手动验收。含已验证的环境配置、参数标定值和大量踩坑结论（剪映 11.9）。当用户要求剪 vlog/生活记录/一天类视频、用剪映自动化生成草稿、做字幕对齐、做封面或片头字卡、或报告字幕延迟/草稿渲染异常时加载。
agent_created: true
---

# 剪映生活流 vlog 自动化流水线

> 来源：两个完整实战项目（2026-11-26 大龙砂锅探店 4K、2026-12-06 工程师的一天 vlog）。所有参数与结论均为实测标定值，环境为剪映专业版 11.9.0.14893 + Windows。

风格/审美规则（探店、知识口播配方）见用户级 skill `jianying-edit-style`，本 skill 只管**流水线与技术**，两者配合使用。

## 环境链路（全部已验证）

| 用途 | 路径/配置 |
|---|---|
| 草稿生成 Python | `C:\Users\lioner\.workbuddy\binaries\python\envs\default\Scripts\python.exe`（装 pyJianYingDraft、imageio_ffmpeg、PIL） |
| ASR Python | 项目下 `.venv-asr/Scripts/python.exe`（Python 3.12 + faster-whisper small，int8 CPU） |
| 模型下载镜像 | `HF_ENDPOINT=https://hf-mirror.com` |
| 剪映目录 | `D:\JianyingPro`，草稿根 `D:\JianyingPro Drafts` |
| 草稿生成必需 | `os.environ["JY_INSTALL_DIR"] = r"D:\JianyingPro\11.9.0.14893"` |

## 流水线（七步，顺序执行）

### 1. 素材扫描
- 用 ffprobe 扫**全部**素材段（含几秒的短 B-roll），登记时长/分辨率/帧率/有无音轨。
- 铁律：动手前扫完所有素材，禁止只看长口播就断言"没有环境镜头"。

### 2. ASR 听写（词级时间戳）
- 用 `scripts/asr_extract.py` 抽音频 → faster-whisper `word_timestamps=True` → 每素材输出 JSON。
- 不把视频路径直接传给 transcribe（av 19.x 不兼容），用 wave 读 float32 numpy 数组。

### 3. 台词规划 + 字幕对齐
- 人工按 ASR JSON 规划每画面块的字幕行 `(中文, 英文)`。
- 用 `scripts/sub_align.py` 做逐句对齐：difflib 匹配台词→字级时间戳，长静音切块、短间隙并块。
- 绝不允许按字数均分字幕时间（会漂移数秒）。

### 4. 生成草稿
- 以 `scripts/gen_draft_template.py` 为骨架：SEGS 段落表驱动，双语字幕两条独立文本轨 + 时间线牌独立轨。
- 字幕版式标定值、时间线牌、片头字卡段全部在模板内写死，按项目微调。

### 5. 封面 + 片头字卡烧图
- 用 `scripts/make_cover_card.py`（PIL 烧图，红黄描边粗圆大字风格）。
- 片头大标题一律烧图（VideoMaterial 支持 jpg/png），禁止用剪映文字渲染做大标题。

### 6. 用户手动验收
- **沙箱/工具拉起的剪映会被静默杀死（1-2 分钟内，无 crash dump），必须请用户手动打开剪映验收。**
- 汇报：总时长/画面块数/字幕条数，请用户重点看片头、字幕、时间线牌。

### 7. 交付五件套自检
封面 + 片头 + 正片 + 字幕 + BGM，缺一不算交付。BGM 轨留空，由用户在剪映 VIP 曲库自选流行音乐（严禁程序合成）。

## 硬性铁律（违反即返工）

1. 短停顿一律不剪，切点只落在两句话之间的静音里（全剪会顿挫卡顿）。
2. 同机位交替缩放已弃用（卡顿感来源），不加 keyframe 缩放。
3. 无合成特效音；BGM 严禁合成，留空轨。
4. 字幕时间必须 ASR 对齐；单文本框严禁混两种字号。
5. 片头/封面大标题烧图，不依赖剪映文字。
6. 先与用户对齐方案再动手；改动用新草稿版本号（V2/V3…），不要原地覆盖删除。

## 参考（按需加载）

- `references/pitfalls.md` — 完整踩坑清单（环境/草稿/字幕/封面/验收），生成草稿前必读。
- `references/vlog-method.md` — 生活流 vlog 方法论与全部标定参数（字幕版式、时间线牌、结构配方、验收清单）。

## 脚本

| 脚本 | 用途 | 关键参数 |
|---|---|---|
| `scripts/asr_extract.py` | 视频抽音频 + 词级 ASR | `python asr_extract.py <audio_dir> <out_dir> <model> <names...>` |
| `scripts/sub_align.py` | 逐句字幕对齐 | `set_asr_dir(path)` 后调 `align(key, st, en, lines)` |
| `scripts/make_cover_card.py` | 封面 + 片头字卡烧图 | `python make_cover_card.py <video> <out_dir> <标题> <英文> <标签>` |
| `scripts/gen_draft_template.py` | 草稿生成骨架 | 复制后改 SEGS 表 / SRC / NAME |
