# -*- coding: utf-8 -*-
"""素材听写：从视频抽 16k 单声道音频 -> faster-whisper 词级时间戳 -> JSON
   用法（ASR 专用 venv）:
     .venv-asr/Scripts/python.exe asr_extract.py <video_dir> <work_dir> DJI_0165 DJI_0174 [--model small]
   输出: <work_dir>/asr/<name>.json
   注意: HF_ENDPOINT=https://hf-mirror.com；transcribe 不传文件路径，用 wave 读数组。
"""
import os
import sys
import json
import time
import subprocess
import shutil

if len(sys.argv) < 4:
    print(__doc__)
    sys.exit(1)

VIDEO_DIR = sys.argv[1]
WORK_DIR = sys.argv[2]
NAMES = [a for a in sys.argv[3:] if not a.startswith("--")]
MODEL_NAME = "small"
if "--model" in sys.argv:
    MODEL_NAME = sys.argv[sys.argv.index("--model") + 1]

AUD = os.path.join(WORK_DIR, "audio")
OUT = os.path.join(WORK_DIR, "asr")
os.makedirs(AUD, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()

# 1) 抽音频
for name in NAMES:
    src = None
    for ext in (".MP4", ".mp4", ".mov", ".MOV"):
        p = os.path.join(VIDEO_DIR, name + ext)
        if os.path.exists(p):
            src = p
            break
    if not src:
        print(f"[skip] 找不到 {name}")
        continue
    wav = os.path.join(AUD, name + ".wav")
    subprocess.run([FF, "-y", "-i", src, "-vn", "-ac", "1", "-ar", "16000", wav],
                   capture_output=True)
    print(f"[audio] {name} -> {wav}")

# 2) 听写
from faster_whisper import WhisperModel
import wave
import numpy as np


def read_wav(p, sr=16000):
    with wave.open(p, "rb") as w:
        assert w.getframerate() == sr, w.getframerate()
        raw = w.readframes(w.getnframes())
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if w.getnchannels() > 1:
        x = x.reshape(-1, w.getnchannels()).mean(axis=1)
    return x


print(f"加载模型 {MODEL_NAME} ...", flush=True)
t0 = time.time()
model = WhisperModel(MODEL_NAME, device="cpu", compute_type="int8",
                     download_root=os.path.join(OUT, "models"))
print(f"模型就绪 {time.time()-t0:.1f}s", flush=True)

PROMPT = "以下是普通话视频口播，内容关于日常生活、美食、通勤、工作记录。"

for name in NAMES:
    wav = os.path.join(AUD, name + ".wav")
    if not os.path.exists(wav):
        continue
    t1 = time.time()
    audio = read_wav(wav)
    segments, info = model.transcribe(
        audio, language="zh", beam_size=5,
        word_timestamps=True,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=250, speech_pad_ms=120),
        condition_on_previous_text=False,
        initial_prompt=PROMPT,
    )
    rows = []
    for s in segments:
        words = [dict(w=w.word, s=round(w.start, 3), e=round(w.end, 3))
                 for w in (s.words or [])]
        rows.append(dict(id=len(rows), start=round(s.start, 3), end=round(s.end, 3),
                         text=s.text.strip(), words=words))
    with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(dict(file=name, duration=info.duration, model=MODEL_NAME,
                       segments=rows), f, ensure_ascii=False, indent=1)
    print(f"{name}: {info.duration:.1f}s -> {len(rows)} 段，耗时 {time.time()-t1:.1f}s", flush=True)
    for r in rows[:6]:
        print(f"   {r['start']:7.2f}-{r['end']:7.2f} {r['text']}")
print("done")
