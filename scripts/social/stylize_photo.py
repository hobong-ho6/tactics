"""재사용이 허락된 인물 사진(Wikimedia Commons CC BY / CC BY-SA 등) → 인터뷰 카드용 일러스트풍 얼굴(평면 색 + 옅은 윤곽 + 원형 비네트).
2026-12-08 사용자 지시 「에메리 실제 사진을 사용하거나 해서 만들어줘」 · 「내려받아 일러스트풍으로」.
사용: python3 -I scripts/social/stylize_photo.py <원본.jpg> scripts/social/photos/<id>.jpg <얼굴 중심 x> <중심 y> <정사각 한 변 px>
⛔ 보도사진·구단 사진 등 라이선스 없는 사진은 쓰지 않는다. 결과의 출처·라이선스는 people.json photo_credit에 적는다(카드 하단에 자동 표기)."""
import sys
from PIL import Image, ImageFilter, ImageOps, ImageDraw, ImageChops, ImageEnhance
src, out, cx, cy, sz = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6])
im = Image.open(src).convert("RGB").crop((cx - sz // 2, cy - sz // 2, cx + sz // 2, cy + sz // 2)).resize((600, 600), Image.LANCZOS)
im = ImageEnhance.Contrast(im).enhance(1.15)
flat = im
for _ in range(2):
    flat = flat.filter(ImageFilter.MedianFilter(5))
flat = flat.quantize(colors=32, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
flat = flat.filter(ImageFilter.MedianFilter(5))   # 양자화가 하이라이트에 남긴 다른 색 점(유니폼 색 등)을 지운다
g = ImageOps.grayscale(im).filter(ImageFilter.GaussianBlur(2.2))
edges = g.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 30 else 0)
lines = Image.new("RGB", im.size, (30, 22, 26))
art = Image.composite(lines, flat, edges.point(lambda v: int(v * .45)))
# 원형 비네트 — 배경(다른 선수들)을 카드 배경색으로 눌러 얼굴에 시선을 모은다
mask = Image.new("L", im.size, 0); d = ImageDraw.Draw(mask); d.ellipse((60, 40, 540, 560), fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(60))
bg = Image.new("RGB", im.size, (24, 28, 48))
Image.composite(art, bg, mask).save(out, quality=90)
