"""Add single-poster photo posts to queue.json.

Every poster that is inside a collection reel (and not already on the page) also goes out
once as its own photo post, one a day, in the slot that day's reel does not use:
  reel at 14:30 -> photo at 19:00;  reel at 19:00 or no reel -> photo at 14:30.
A poster goes out after its own collection reel when possible, and two posters from the same
collection are never posted on back-to-back days if another collection is available.

Instagram fetches photos from a public URL, so the JPEGs are also written to the public repo
imakash4041/smtrophy-ig-media (MEDIA_REPO below). Push that repo before the first photo slot.

  python make_image_posts.py          # (re)build images/, captions/P-*.txt and queue entries
  python make_image_posts.py stories  # add a promo story (with music) 90 min after every photo post
  python make_image_posts.py bgm      # (re)apply the background music to pending photo-post stories
Already-posted entries are never rewritten.
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

from PIL import Image

import build_queue as B

HERE = Path(__file__).resolve().parent
MEDIA_REPO = HERE.parent / "smtrophy-ig-media"
RAW = "https://raw.githubusercontent.com/imakash4041/smtrophy-ig-media/main"
QUEUE = HERE / "queue.json"
START = dt.date(2026, 12, 6)

KEYWORD = {
    "A-cricket": ("Cricket trophy", "🏏"),
    "B-league": ("Tournament trophy", "🏆"),
    "C-crown": ("Crown trophy", "👑"),
    "D-royal": ("Award trophy", "👑"),
    "E-glitter": ("Sports day trophy", "✨"),
    "F-gold": ("Gold trophy cup", "🏆"),
    "G-silver": ("Steel trophy", "🥈"),
    "H-tall": ("Big trophy", "💪"),
    "I-modern": ("Modern trophy", "⚡"),
    "J-mix": ("New trophy", "🔥"),
}
PLACES = ["in Pune", "near Bhor", "in Pune", "near Shirwal & Satara", "in Pune", "near Kapurhol"]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def caption(gid, name, i):
    g = B.GROUPS[gid]
    kw, emo = KEYWORD[gid]
    line = f"{kw} {PLACES[i % len(PLACES)]} {emo} {name}, now at our Kapurhol shop."
    assert len(line) <= 125, line
    return (f"{line}\n\n"
            "💬 DM or WhatsApp us for the price and sizes. Save this for your next tournament 🔖\n"
            "✅ Custom name plate & engraving  ✅ Bulk rates for tournaments\n\n"
            f"{B.seo(i)}\n{B.SEO_MR}\n\n{B.CONTACT}\n\n{B.hashtags(g['tags'], i)}")


def schedule(reels):
    """One photo slot per day from START, avoiding that day's reel slot."""
    by_day = {}
    for e in reels:
        w = dt.datetime.fromisoformat(e["when"])
        by_day.setdefault(w.date(), []).append(w.strftime("%H:%M"))
    d = max(START, dt.date.today() + dt.timedelta(days=1))
    while True:
        used = by_day.get(d, [])
        yield f"{d.isoformat()}T{'19:00' if '14:30' in used else '14:30'}"
        d += dt.timedelta(days=1)


def main():
    q = json.load(open(QUEUE, encoding="utf-8"))
    old = {e["id"]: e for e in q}
    q = [e for e in q if e.get("kind") != "image" or e.get("status") == "posted"]
    done = {e["id"] for e in q if e.get("kind") == "image"}
    reels = [e for e in q if e.get("kind", "reel") == "reel"]
    reel_when = {e["id"]: e["when"] for e in reels}

    todo = {gid: [(k, f, n) for k, (f, n) in enumerate(zip(g["files"], g["names"]))]
            for gid, g in B.GROUPS.items()}
    (HERE / "images").mkdir(exist_ok=True)
    MEDIA_REPO.mkdir(exist_ok=True)

    slots, last, i = schedule(reels), None, 0
    when = next(slots)
    while any(todo.values()):
        live = [g for g in todo if todo[g] and reel_when[g] < when] or [g for g in todo if todo[g]]
        pick = [g for g in live if g != last] or live
        gid = max(pick, key=lambda g: (len(todo[g]), -list(B.GROUPS).index(g)))
        k, fname, name = todo[gid].pop(0)
        last = gid
        pid = f"P-{gid[0]}{k + 1}-{slug(name.split('(')[0])}"
        if pid in done:
            continue
        this, when = when, next(slots)
        jpg = f"{pid}.jpg"
        im = Image.open(B.P / fname).convert("RGB")
        for out in (HERE / "images" / jpg, MEDIA_REPO / jpg):
            im.save(out, "JPEG", quality=92, optimize=True)
        (HERE / "captions" / f"{pid}.txt").write_text(caption(gid, name, i), encoding="utf-8")
        e = old.get(pid, {})
        q.append(dict(
            id=pid, kind="image", when=this, media=f"images/{jpg}", image_url=f"{RAW}/{jpg}",
            caption_file=f"captions/{pid}.txt", sources=[fname], collection=gid,
            alt_text=f"{name} trophy by SM Sports And Trophy House, Kapurhol, Pune",
            location_id=B.LOCATION_BHOR, ai_label=False,
            status="pending", attempts=e.get("attempts", 0) if e.get("status") == "pending" else 0,
            media_id=None, permalink=None, sha256=None, posted_at=None))
        i += 1
    json.dump(q, open(QUEUE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    n = sum(e.get("kind") == "image" for e in q)
    print(f"{n} photo posts in queue; last one {max(e['when'] for e in q if e.get('kind') == 'image')}")


BGM = HERE / "stories" / "_bgm.wav"


def add_bgm(mp4):
    """Replace the story's audio with the same royalty-free bed the collection reels use
    (synthesised by make_collection_reel.py: 120 BPM, D-Bm-G-A), faded in/out, about -16 LUFS."""
    import os
    import subprocess
    import make_collection_reel as M
    if not BGM.exists():
        M.make_audio(10.0, 0, BGM)
    tmp = mp4.with_suffix(".bgm.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-i", str(BGM),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", "afade=t=in:d=0.4,loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", "-shortest",
                    "-movflags", "+faststart", str(tmp)], check=True)
    os.replace(tmp, mp4)


def bgm_all():
    q = json.load(open(QUEUE, encoding="utf-8"))
    n = 0
    for e in q:
        if e.get("kind") == "story" and str(e.get("after", "")).startswith("P-") and e["status"] == "pending":
            add_bgm(HERE / e["media"])
            n += 1
    print(f"music added to {n} stories")


def stories():
    """One promo story per photo post, 90 min after it: the poster on a blurred 9:16 background,
    "NEW POST ON OUR PAGE" pill, and the pin badge of the area cluster that post's caption targets."""
    import subprocess
    import sys
    import tempfile
    q = json.load(open(QUEUE, encoding="utf-8"))
    have = {e["id"] for e in q}
    tag_to_pin = {c["tag"]: c["pin"] for c in B.CLUSTERS}
    n = 0
    for e in [e for e in q if e.get("kind") == "image" and e["status"] == "pending"]:
        sid = f"S-{e['id']}"
        if sid in have:
            continue
        tag = (HERE / e["caption_file"]).read_text(encoding="utf-8").split()[-1]
        pin = tag_to_pin[tag]
        out = HERE / "stories" / f"{sid}.mp4"
        if not out.exists():
            with tempfile.TemporaryDirectory() as td:
                still = Path(td) / "still.mp4"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(HERE / e["media"]),
                                "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "10", "-vf",
                                "scale=2160:2160,zoompan=z='1+0.0004*on':x='iw/2-(iw/zoom/2)':"
                                "y='ih/2-(ih/zoom/2)':d=300:s=1080x1080:fps=30,format=yuv420p",
                                "-c:v", "libx264", "-crf", "18", "-c:a", "aac", "-shortest", str(still)],
                               check=True)
                subprocess.run([sys.executable, str(HERE / "make_story.py"), str(still), pin, str(out),
                                "10", "NEW POST ON OUR PAGE"], check=True)
            add_bgm(out)
        swhen = (dt.datetime.fromisoformat(e["when"]) + dt.timedelta(minutes=90)).strftime("%Y-%m-%dT%H:%M")
        q.append(dict(id=sid, kind="story", after=e["id"], when=swhen, media=f"stories/{sid}.mp4",
                      caption_file=None, sources=[e["media"]], areas=pin, location_id=B.LOCATION_BHOR,
                      status="pending", attempts=0, media_id=None, permalink=None, sha256=None,
                      posted_at=None))
        n += 1
    json.dump(q, open(QUEUE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{n} photo-post stories added")


if __name__ == "__main__":
    {"stories": stories, "bgm": bgm_all}.get(sys.argv[1] if sys.argv[1:] else "", main)()
