"""Render a 'collection reel' from 3-4 square product posters.

1080x1920, 30 fps, 120 BPM. Each poster gets 4 beats (2.0 s) with a slow push-in
and a numbered badge, cut on the beat with a fast slide. End card: 2x2 grid of the
same posters with their numbers and "COMMENT YOUR PICK", which drives comments.
Music is synthesised here (royalty-free), mastered to about -14 LUFS.

usage: python make_collection_reel.py spec.json out.mp4
spec: {"hook": "4 CRICKET TROPHIES", "kicker": "NEW ARRIVALS", "posters": [paths...]}
"""
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.signal import butter, sosfilt

W, H, FPS = 1080, 1920, 30
BEAT = 0.5
PER = 4 * BEAT            # seconds per poster
END = 3.0                 # end card
FONTS = Path.home() / ".claude/skills/image-reel/assets/fonts"
ANTON = str(FONTS / "Anton-Regular.ttf")
MONT = str(FONTS / "Montserrat.ttf")
CREAM_TOP, CREAM_BOT = (246, 238, 222), (231, 217, 190)
INK, GOLD, RED = (28, 22, 16), (176, 132, 40), (150, 30, 30)
SR = 48000


def font(path, size, weight=None):
    f = ImageFont.truetype(path, size)
    if weight:
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
    return f


def bg():
    g = np.linspace(0, 1, H)[:, None]
    arr = (np.array(CREAM_TOP) * (1 - g) + np.array(CREAM_BOT) * g)[:, None, :]
    arr = np.repeat(arr, W, 1).astype(np.uint8)
    return Image.fromarray(arr.squeeze(), "RGB") if arr.ndim == 3 else Image.fromarray(arr[:, :, 0, :])


def centered(d, y, text, f, fill):
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill)


def load_poster(p):
    im = Image.open(p)
    if im.mode != "RGB":
        im = im.convert("RGBA")
        base = Image.new("RGBA", im.size, (255, 255, 255, 255))
        base.alpha_composite(im)
        im = base.convert("RGB")
    return im.resize((1080, 1080), Image.LANCZOS)


def badge(n, size=110):
    b = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(b)
    d.ellipse((0, 0, size - 1, size - 1), fill=RED + (255,), outline=(255, 230, 170, 255), width=5)
    f = font(ANTON, int(size * 0.62))
    t = str(n)
    w = d.textlength(t, font=f)
    d.text(((size - w) / 2, size * 0.12), t, font=f, fill=(255, 255, 255, 255))
    return b


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def header(base, kicker, hook, alpha=1.0):
    d = ImageDraw.Draw(base)
    centered(d, 250, kicker, font(MONT, 34, "Bold"), GOLD)
    f = font(ANTON, 104)
    while d.textlength(hook, font=f) > W - 120:
        f = font(ANTON, f.size - 4)
    centered(d, 296, hook, f, INK)


def render_frames(spec):
    posters = [load_poster(p) for p in spec["posters"]]
    n = len(posters)
    base_bg = bg()
    total = n * PER + END
    frames = int(round(total * FPS))
    footer_f = font(MONT, 34, "SemiBold")
    for i in range(frames):
        t = i / FPS
        can = base_bg.copy()
        if t < n * PER:
            k = int(t // PER)
            lt = t - k * PER
            header(can, spec.get("kicker", "NEW ARRIVALS"), spec["hook"])
            # push-in
            z = 1.0 + 0.06 * (lt / PER)
            size = int(1000 * z)
            im = posters[k].resize((size, size), Image.BILINEAR)
            x = (W - size) // 2
            y = 470 + (1000 - size) // 2
            # slide in from right over first 0.2s (not for the very first poster)
            if k > 0 and lt < 0.2:
                off = int((1 - ease(lt / 0.2)) * W)
                prev = posters[k - 1].resize((1060, 1060), Image.BILINEAR)
                can.paste(prev, ((W - 1060) // 2 - (W - off), 470 - 30))
                x += off
            shadow = Image.new("RGBA", (size + 60, size + 60), (0, 0, 0, 0))
            ImageDraw.Draw(shadow).rectangle((30, 40, size + 30, size + 40), fill=(60, 40, 10, 90))
            shadow = shadow.filter(ImageFilter.GaussianBlur(18))
            can.paste(shadow, (x - 30, y - 30), shadow)
            can.paste(im, (x, y))
            bsz = 120
            pop = ease(lt / 0.25)
            bs = max(1, int(bsz * (0.6 + 0.4 * pop)))
            b = badge(k + 1, bs)
            can.paste(b, (x + 95 - bs // 2, y + 95 - bs // 2), b)
            # progress dots
            d = ImageDraw.Draw(can)
            for j in range(n):
                cx = W / 2 + (j - (n - 1) / 2) * 34
                r = 9 if j == k else 6
                d.ellipse((cx - r, 445 - r, cx + r, 445 + r), fill=INK if j == k else (190, 170, 130))
            centered(d, 1500, "DM FOR PRICE  |  KAPURHOL, PUNE", footer_f, INK)
        else:
            lt = t - n * PER
            d = ImageDraw.Draw(can)
            centered(d, 250, "WHICH ONE IS YOUR PICK?", font(ANTON, 92), INK)
            cell = 470
            gx, gy = (W - 2 * cell - 20) // 2, 420
            for j, p in enumerate(posters):
                a = ease((lt - j * 0.08) / 0.3)
                if a <= 0:
                    continue
                s = max(1, int(cell * (0.85 + 0.15 * a)))
                im = p.resize((s, s), Image.BILINEAR)
                cx = gx + (j % 2) * (cell + 20) + (cell - s) // 2
                cy = gy + (j // 2) * (cell + 20) + (cell - s) // 2
                can.paste(im, (cx, cy))
                b = badge(j + 1, 84)
                can.paste(b, (cx + 10, cy + 10), b)
            nums = ", ".join(str(j + 1) for j in range(n - 1)) + f" OR {n}"
            centered(d, 1410, f"COMMENT {nums}", font(ANTON, 76), RED)
            centered(d, 1510, "DM FOR PRICE  |  @smsportstrophy", footer_f, INK)
        yield can.tobytes()


# ------------------------------------------------------------------ audio

def lp(x, fc):
    return sosfilt(butter(2, fc, "low", fs=SR, output="sos"), x)


def hp(x, fc):
    return sosfilt(butter(2, fc, "high", fs=SR, output="sos"), x)


def make_audio(total, n, path):
    N = int(total * SR)
    buf = np.zeros((N, 2))
    rng = np.random.default_rng(7)
    t = np.arange(N) / SR

    def add(sig, at, g=1.0):
        i = int(at * SR)
        j = min(N, i + len(sig))
        if j > i:
            s = sig[: j - i]
            buf[i:j] += (np.stack([s, s], 1) if s.ndim == 1 else s) * g

    # kick
    kt = np.arange(int(0.35 * SR)) / SR
    kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 9)
    # hat
    hat = hp(rng.standard_normal(int(0.05 * SR)), 7000) * np.exp(-np.arange(int(0.05 * SR)) / SR * 80)
    # clap
    ct = np.arange(int(0.2 * SR)) / SR
    clap = hp(rng.standard_normal(len(ct)), 1200) * np.exp(-ct * 25)
    beats = int(total / BEAT)
    for b in range(beats):
        at = b * BEAT
        if at > total - 1.0:
            break
        add(kick, at, 0.9)
        add(hat, at + BEAT / 2, 0.25)
        if b % 2 == 1:
            add(clap, at, 0.35)
    # chords: D maj7, Bm7, G maj7, A  (one per 2 beats)
    chords = [[62, 66, 69, 73], [59, 62, 66, 69], [55, 59, 62, 66], [57, 61, 64, 69]]
    bars = int(total / (2 * BEAT)) + 1
    for c in range(bars):
        at = c * 2 * BEAT
        notes = chords[c % 4]
        dur = 2 * BEAT
        nt = np.arange(int(dur * SR)) / SR
        envl = np.minimum(1, nt / 0.02) * np.exp(-nt * 1.2)
        pad = sum(np.sin(2 * np.pi * 440 * 2 ** ((m - 69) / 12) * nt) for m in notes) / 4
        add(lp(pad * envl, 2500), at, 0.22)
        root = 440 * 2 ** ((notes[0] - 12 - 69) / 12)
        bass = np.sin(2 * np.pi * root * nt) * np.exp(-nt * 3)
        add(bass, at, 0.35)
    # whoosh into each cut + riser into end card
    for k in range(1, n + 1):
        at = k * PER
        wl = int(0.35 * SR)
        wn = rng.standard_normal(wl)
        sweep = np.linspace(0, 1, wl) ** 2
        add(hp(wn, 2500) * sweep * 0.5, at - 0.35, 0.5)
    # fade out
    fade = np.clip((total - t) / 1.2, 0, 1)[:, None]
    buf *= fade
    buf /= max(1e-9, np.abs(buf).max()) / 0.8
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((buf * 32767).astype(np.int16).tobytes())


def main():
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    out = Path(sys.argv[2])
    n = len(spec["posters"])
    total = n * PER + END
    wav = out.with_suffix(".wav")
    make_audio(total, n, wav)
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(wav),
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-g", "60",
           "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
           "-shortest", "-movflags", "+faststart", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fr in render_frames(spec):
        p.stdin.write(fr)
    p.stdin.close()
    p.wait()
    wav.unlink(missing_ok=True)
    if p.returncode:
        sys.exit(p.returncode)
    print("wrote", out)


if __name__ == "__main__":
    main()
