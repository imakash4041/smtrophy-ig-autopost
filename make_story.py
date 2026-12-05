"""Turn a reel into a 9:16 story video that promotes it.

Layout: the reel shrunk to 72% on a blurred, darkened copy of itself; "NEW REEL ON OUR PAGE"
pill at the top; a tilted white location-pin badge (drawn, not an Instagram sticker: the API
cannot add real stickers) naming the target areas; "DM FOR PRICE" line under the video.
Story UI covers roughly the top 200 px and bottom 250 px, so nothing important sits there.

usage: python make_story.py reel.mp4 "KONDHWA · NIBM · KATRAJ" out.mp4 [max_seconds] [pill text]
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FONTS = Path.home() / ".claude/skills/image-reel/assets/fonts"
ANTON = str(FONTS / "Anton-Regular.ttf")
MONT = str(FONTS / "Montserrat.ttf")
RED = (214, 41, 62)


def mont(size, weight="Bold"):
    f = ImageFont.truetype(MONT, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def pin_icon(size, color=RED):
    s = size * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = s * 0.32
    cx, cy = s / 2, s * 0.36
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    d.polygon([(cx - r * 0.86, cy + r * 0.5), (cx + r * 0.86, cy + r * 0.5), (cx, s * 0.95)], fill=color)
    d.ellipse((cx - r * 0.42, cy - r * 0.42, cx + r * 0.42, cy + r * 0.42), fill=(255, 255, 255, 255))
    return im.resize((size, size), Image.LANCZOS)


def overlay(areas, pill="NEW REEL ON OUR PAGE"):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # top pill
    f = mont(40, "ExtraBold")
    txt = pill
    tw = d.textlength(txt, font=f)
    x0 = (W - tw) / 2 - 36
    d.rounded_rectangle((x0, 228, x0 + tw + 72, 300), radius=36, fill=(255, 255, 255, 240))
    d.text(((W - tw) / 2, 240), txt, font=f, fill=(20, 20, 20, 255))
    # location badge (sticker look), tilted
    fb = mont(50, "ExtraBold")
    label = areas.upper()
    while d.textlength(label, font=fb) > 700 and fb.size > 30:
        fb = mont(fb.size - 2, "ExtraBold")
    lw = int(d.textlength(label, font=fb))
    bw, bh = lw + 140, 104
    badge = Image.new("RGBA", (bw + 20, bh + 20), (0, 0, 0, 0))
    bd = ImageDraw.Draw(badge)
    bd.rounded_rectangle((10, 14, bw + 10, bh + 14), radius=22, fill=(0, 0, 0, 70))
    bd.rounded_rectangle((10, 10, bw + 10, bh + 10), radius=22, fill=(255, 255, 255, 255))
    badge.alpha_composite(pin_icon(64), (36, 10 + (bh - 64) // 2))
    bd.text((112, 10 + (bh - fb.size) // 2 - 6), label, font=fb, fill=RED)
    badge = badge.rotate(-4, resample=Image.BICUBIC, expand=True)
    ov.alpha_composite(badge, ((W - badge.width) // 2, 1395))
    # CTA under the video
    fc = mont(40, "Bold")
    cta = "DM FOR PRICE  ·  WHATSAPP 98213 63548"
    cw = d.textlength(cta, font=fc)
    d.text(((W - cw) / 2 + 2, 1612), cta, font=fc, fill=(0, 0, 0, 160))
    d.text(((W - cw) / 2, 1610), cta, font=fc, fill=(255, 255, 255, 255))
    return ov


def main():
    reel, areas, out = sys.argv[1], sys.argv[2], sys.argv[3]
    max_s = float(sys.argv[4]) if len(sys.argv) > 4 else 30
    pill = sys.argv[5] if len(sys.argv) > 5 else "NEW REEL ON OUR PAGE"
    with tempfile.TemporaryDirectory() as td:
        png = Path(td) / "ov.png"
        overlay(areas, pill).save(png)
        dims = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                               "stream=width,height", "-of", "csv=p=0", reel],
                              capture_output=True, text=True).stdout.strip().split(",")
        if int(dims[0]) / int(dims[1]) > 0.9:          # square poster: big, between pill and badge
            fg_w = fg_h = 960
            fy = 380
        else:                                           # 9:16 reel
            fg_w = int(W * 0.72) // 2 * 2
            fg_h = int(H * 0.72) // 2 * 2
            fy = 320
        flt = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
               f"boxblur=30:3,eq=brightness=-0.22:saturation=0.8[bg];"
               f"[0:v]scale={fg_w}:{fg_h}:force_original_aspect_ratio=decrease,"
               f"pad={fg_w}:{fg_h}:(ow-iw)/2:(oh-ih)/2:color=black[fg];"
               f"[bg][fg]overlay=(W-w)/2:{fy}[v1];[v1][1:v]overlay=0:0,fps=30,format=yuv420p[v]")
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", reel, "-i", str(png),
               "-filter_complex", flt, "-map", "[v]", "-map", "0:a?", "-t", str(max_s),
               "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-profile:v", "high",
               "-maxrate", "12M", "-bufsize", "24M", "-g", "60",
               "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
               "-movflags", "+faststart", out]
        subprocess.run(cmd, check=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
