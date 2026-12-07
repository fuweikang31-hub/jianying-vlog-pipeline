# -*- coding: utf-8 -*-
"""封面 + 片头字卡烧图（红黄描边粗圆大字风格，用户验证过的好评样式）
   用法（default env，需 PIL + imageio_ffmpeg）:
     python make_cover_card.py <视频路径> <输出目录> <标题> <英文标语> <身份标签> [DAY标]
   输出:
     <out>/封面.jpg (1920x1080) + 封面-小图.jpg (480x270) + 片头字卡.jpg (1920x1080)
   注意: 华文琥珀 STHUPO 缺繁体字（龍/鍋），标题用简体。
"""
import subprocess
import sys
import os
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

if len(sys.argv) < 6:
    print(__doc__)
    sys.exit(1)

SRC, OUT_DIR, TITLE, SUB_EN, TAG = sys.argv[1:6]
DAY = sys.argv[6] if len(sys.argv) > 6 else "DAY 1"
os.makedirs(OUT_DIR, exist_ok=True)
ff = imageio_ffmpeg.get_ffmpeg_exe()

MSYHBD = r"C:\Windows\Fonts\msyhbd.ttc"
MSYH = r"C:\Windows\Fonts\msyh.ttc"
HUPO = r"C:\Windows\Fonts\STHUPO.TTF"

YELLOW = (255, 214, 40)
RED = (222, 52, 20)
SHADOW = (55, 18, 6)

tmp = os.path.join(OUT_DIR, "_frame_src.png")
subprocess.run([ff, "-y", "-ss", "4.0", "-i", SRC, "-frames:v", "1",
                "-vf", "scale=1920:1080", tmp], capture_output=True)
frame = Image.open(tmp).convert("RGB")
os.remove(tmp)


def draw_big_title(dr, title, cx_mode, y, size, stroke=16):
    """黄字红描边 + 深色投影。cx_mode: "center" 或 x 左上角"""
    f = ImageFont.truetype(HUPO, size)
    tw = dr.textlength(title, font=f)
    x = (dr._image.width - tw) // 2 if cx_mode == "center" else cx_mode
    dr.text((x + size * 0.06, y + size * 0.07), title, font=f,
            fill=SHADOW, stroke_width=stroke - 2, stroke_fill=SHADOW)
    dr.text((x, y), title, font=f, fill=YELLOW, stroke_width=stroke, stroke_fill=RED)
    return x, tw, f


def draw_white_en(dr, en, y, size=44):
    f = ImageFont.truetype(MSYHBD, size)
    ew = dr.textlength(en, font=f)
    x = (dr._image.width - ew) // 2
    dr.text((x, y), en, font=f, fill=(255, 255, 255),
            stroke_width=7, stroke_fill=(0, 0, 0))
    return ew


def draw_tag_capsule(dr, tag, x0=56, y0=52, dark=True):
    f = ImageFont.truetype(MSYHBD, 42)
    tw = dr.textlength(tag, font=f)
    dr.rounded_rectangle([x0, y0, x0 + tw + 48, y0 + 42 + 34], radius=18,
                         fill=(10, 10, 10) if dark else (255, 255, 255))
    dr.text((x0 + 24, y0 + 15), tag, font=f,
            fill=(255, 255, 255) if dark else (10, 10, 10))
    return tw


def draw_day_badge(dr, day, W):
    f = ImageFont.truetype(MSYHBD, 46)
    dw = dr.textlength(day, font=f)
    dx, dy = W - dw - 100, 52
    dr.rounded_rectangle([dx, dy, dx + dw + 44, dy + 46 + 34], radius=18,
                         fill=(212, 42, 24))
    dr.text((dx + 22, dy + 15), day, font=f, fill=(255, 255, 255))


# ================= 封面：原画质帧 + 左上标签 + 右上角标 + 底部大标题 =================
im = frame.copy()
im = ImageEnhance.Brightness(im).enhance(1.06)
im = ImageEnhance.Color(im).enhance(1.12)
im = ImageEnhance.Contrast(im).enhance(1.04)
dr = ImageDraw.Draw(im)
W, H = im.size
draw_tag_capsule(dr, TAG)
draw_day_badge(dr, DAY, W)
_, tw, _ = draw_big_title(dr, TITLE, "center", int(H * 0.685), 148, stroke=16)
draw_white_en(dr, SUB_EN, int(H * 0.685) + 176)
cover_path = os.path.join(OUT_DIR, "封面.jpg")
im.save(cover_path, quality=95)
im.resize((480, 270), Image.LANCZOS).save(
    os.path.join(OUT_DIR, "封面-小图.jpg"), quality=90)
print("封面 ->", cover_path)

# ================= 片头字卡：虚化压暗底 + 暗角 + 居中排版 =================
card = frame.filter(ImageFilter.GaussianBlur(22))
card = ImageEnhance.Brightness(card).enhance(0.52)
card = ImageEnhance.Color(card).enhance(1.10)
grad = Image.new("L", (1, 1080))
for y in range(1080):
    grad.putpixel((0, y), int(120 * (abs(y - 540) / 540) ** 1.5))
dark = Image.new("RGB", (1920, 1080), (0, 0, 0))
card = Image.composite(dark, card, grad.resize((1920, 1080)))
dr = ImageDraw.Draw(card)

f_tag = ImageFont.truetype(MSYHBD, 40)
tw = dr.textlength(TAG, font=f_tag)
dr.text(((1920 - tw) // 2, 150), TAG, font=f_tag, fill=(235, 235, 235))

f_day = ImageFont.truetype(MSYHBD, 44)
day_sp = " ".join(DAY)
dw = dr.textlength(day_sp, font=f_day)
dr.text(((1920 - dw) // 2, 300), day_sp, font=f_day, fill=(255, 205, 60))

x, tw, _ = draw_big_title(dr, TITLE, "center", 430, 185, stroke=18)
draw_white_en(dr, SUB_EN, 680)
dr.line([x + 40, 770, x + tw - 40, 770], fill=(255, 205, 60), width=3)

card_path = os.path.join(OUT_DIR, "片头字卡.jpg")
card.save(card_path, quality=95)
print("片头字卡 ->", card_path)
