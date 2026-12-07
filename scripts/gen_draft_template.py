# -*- coding: utf-8 -*-
"""pyJianYingDraft 草稿生成骨架（生活流 vlog，1080p30，剪映 11.9）
   复制本文件后改三处：SRC 素材表 / NAME 草稿名 / SEGS 段落表。
   结构：片头字卡(2.2s) -> 叠化 -> SEGS 画面块 + 双语字幕 + 顶部时间线牌 + 落版；BGM 轨留空。
   运行环境：default python env，需 os.environ["JY_INSTALL_DIR"] 指向剪映目录。
"""
import os
import sys
import shutil
import json

sys.path.insert(0, r"C:\Users\lioner\.workbuddy\binaries\python\envs\default\Lib\site-packages")
os.environ["JY_INSTALL_DIR"] = r"D:\JianyingPro\11.9.0.14893"

from pyJianYingDraft import (
    DraftFolder, VideoMaterial, VideoSegment,
    TextSegment, TextStyle, TextBorder, TrackSpec, TrackType,
    ClipSettings, trange_seconds, TextIntro, TextOutro, TransitionType, FontType,
)

# ============ 项目配置（改这里） ============
DRAFT_ROOT = r"D:\JianyingPro Drafts"
DIR = r"D:\剪辑视频\<项目目录>"
NAME = "项目名-V1"
CARD = os.path.join(DIR, "成片", "片头字卡.jpg")   # make_cover_card.py 产出
COVER = os.path.join(DIR, "成片", "封面.jpg")
CARD_DUR = 2.2

SRC = {i: os.path.join(DIR, f"DJI_{i:04d}.MP4") for i in (165, 166)}
# ==========================================

folder = DraftFolder(DRAFT_ROOT)
if folder.has_draft(NAME):
    folder.remove(NAME)
script = folder.create_draft(NAME, 1920, 1080, 30, allow_replace=True)
script.append_track(TrackSpec(TrackType.video))
script.append_track(TrackSpec(TrackType.audio, name="BGM"))          # 留空：用户在剪映曲库自选
script.append_track(TrackSpec(TrackType.text, name="中文"))
script.append_track(TrackSpec(TrackType.text, name="英文"))
script.append_track(TrackSpec(TrackType.text, name="时间线"))

mat = {i: VideoMaterial(p_) for i, p_ in SRC.items()}

# ============ 字幕版式标定值（1080p 画布，勿随意改） ============
CN_SIZE, EN_SIZE = 5.5, 4.8
CN_Y, EN_Y = -0.605, -0.73
CN_BORDER = TextBorder(color=(0.0, 0.0, 0.0), width=32)
EN_BORDER = TextBorder(color=(0.0, 0.0, 0.0), width=25)
st_cn = TextStyle(size=CN_SIZE, bold=True, color=(1.0, 1.0, 1.0), align=1)
st_en = TextStyle(size=EN_SIZE, bold=False, color=(0.97, 0.97, 0.97), align=1)

# 时间线牌：顶部居中黄字黑描边
TL_STYLE = TextStyle(size=3.8, bold=True, color=(1.0, 0.85, 0.25), align=1)
TL_BORDER = TextBorder(color=(0.03, 0.02, 0.01), width=26)
TL_Y = 0.78

# ============ 段落表（改这里） ============
# (素材key, 素材内s0, 素材内s1, subs=[(cs,ce,中文,英文)...], 时间线牌, 叠化from_prev)
SEGS = [
    ("165", 0.00, 4.64, [], None, True),     # 开场由片头字卡叠化接入
    ("165", 27.74, 40.36, [
        (27.74, 34.17, "牛排 再加点昨天的虾滑和肥牛", "Steak + yesterday's shrimp & beef"),
        (37.50, 40.36, "加入空气炸锅", "Into the air fryer"),
    ], "07:30 · 做减脂餐", False),
]

# ============ 片头字卡（图片素材段） ============
POS = CARD_DUR
n_blocks = 1
mat_card = VideoMaterial(CARD)
script.add_segment(VideoSegment(mat_card, target_timerange=trange_seconds(0, duration=CARD_DUR)))

for key, s0, s1, subs, stamp, dissolve in SEGS:
    dur = s1 - s0
    seg = VideoSegment(mat[int(key)],
                       target_timerange=trange_seconds(POS, duration=dur),
                       source_timerange=trange_seconds(s0, duration=dur))
    if dissolve:
        seg.add_transition(TransitionType["叠化"], duration="0.35s")
    script.add_segment(seg)
    n_blocks += 1

    # 字幕：素材时间 -> 片内时间
    for cs, ce, cn, en in subs:
        a = max(cs, s0)
        b = min(ce, s1)
        if b - a < 0.30:
            b = min(a + 0.60, s1)
        t0 = POS + (a - s0)
        d0 = b - a
        script.add_segment(TextSegment(cn, trange_seconds(t0, duration=d0),
                                       style=st_cn, border=CN_BORDER,
                                       clip_settings=ClipSettings(transform_y=CN_Y)),
                           track="中文")
        script.add_segment(TextSegment(en, trange_seconds(t0, duration=d0),
                                       style=st_en, border=EN_BORDER,
                                       clip_settings=ClipSettings(transform_y=EN_Y)),
                           track="英文")

    # 顶部时间线牌
    if stamp:
        st_seg = TextSegment(stamp, trange_seconds(POS + 0.15, duration=min(dur - 0.3, 3.2)),
                             style=TL_STYLE, border=TL_BORDER, font=FontType["站酷酷黑体"],
                             clip_settings=ClipSettings(transform_x=0.0, transform_y=TL_Y))
        st_seg.add_animation(TextIntro["渐显"], duration="0.25s")
        st_seg.add_animation(TextOutro["渐隐"], duration="0.25s")
        script.add_segment(st_seg, track="时间线")

    POS += dur

TOTAL = POS
print(f"总长 {TOTAL:.2f}s | 画面块 {n_blocks}")

# ============ 落版（片尾） ============
end_cn = TextSegment("DAY 1 · 明天见", trange_seconds(TOTAL - 3.0, duration=2.9),
                     style=TextStyle(size=6.2, bold=True, color=(1.0, 1.0, 1.0), align=1),
                     border=TextBorder(color=(0.0, 0.0, 0.0), width=30),
                     clip_settings=ClipSettings(transform_y=-0.30))
end_cn.add_animation(TextIntro["渐显"], duration="0.4s")
end_cn.add_animation(TextOutro["渐隐"], duration="0.5s")
script.add_segment(end_cn, track="时间线")

script.save()
print("saved:", os.path.join(DRAFT_ROOT, NAME))

# ============ 封面落地（draft 列表缩略图） ============
from PIL import Image
dpath = os.path.join(DRAFT_ROOT, NAME)
Image.open(COVER).save(os.path.join(dpath, "draft_cover.jpg"), quality=95)
Image.open(COVER).resize((480, 270), Image.LANCZOS).save(
    os.path.join(dpath, "draft_local_cover.jpg"), quality=90)
info = os.path.join(dpath, "draft_info.json")
with open(info, "r", encoding="utf-8") as f:
    d = json.load(f)
d["static_cover_image_path"] = os.path.join(dpath, "draft_cover.jpg")
d["cover_image_path"] = os.path.join(dpath, "draft_cover.jpg")
with open(info, "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False)
print("封面已写入")
