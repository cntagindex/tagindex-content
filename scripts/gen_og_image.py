"""生成分享用 og-image.png（1200x630），供 og:image / twitter:image 使用。
用法：uv run --with pillow python scripts/gen_og_image.py
"""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "public", "og-image.png")

# 顶部 indigo -> 底部 cyan 渐变
img = Image.new("RGB", (W, H))
d = ImageDraw.Draw(img)
top, bottom = (99, 102, 241), (6, 182, 212)
for y in range(H):
    t = y / H
    c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
    d.line([(0, y), (W, y)], fill=c)

# 底部轻微压暗，提升文字对比
overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
od = ImageDraw.Draw(overlay)
od.rectangle([0, int(H * 0.45), W, H], fill=(0, 0, 0, 55))
img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
d = ImageDraw.Draw(img)

# 字体（微软雅黑，支持中文）
try:
    f_title = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 150)
    f_sub = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 54)
except Exception:
    f_title = f_sub = ImageFont.load_default()

d.text((W // 2, H // 2 - 46), "TagIndex", font=f_title, fill="white", anchor="mm")
d.text((W // 2, H // 2 + 66), "用多维标签，精准发现 AI 工具", font=f_sub, fill=(235, 242, 255), anchor="mm")

img.save(OUT, "PNG")
print(f"✅ 已生成 {OUT} ({img.size[0]}x{img.size[1]})")
