"""Posts the next due item (reel, photo post or story) from queue.json. Meant to be run every 15 minutes by
Windows Task Scheduler ("SM Instagram Autopost").

  python autopost.py run        # post at most one due item, then exit
  python autopost.py status     # show the queue
  python autopost.py validate   # check every queued file + caption, post nothing

Safety rules (all enforced here):
  * at most ONE post per run, and never two posts within MIN_GAP hours
  * a file whose sha256 was already posted is skipped as a duplicate
  * the caption's first line is compared to the last 50 live posts; a match is skipped
  * if the PC was off and a slot is more than LATE_LIMIT hours late, the item moves to
    the same time next day instead of posting at an odd hour
  * a container that reached Instagram but whose result was not saved is recovered,
    not re-posted
  * create a file named PAUSE in this folder to stop all posting
"""
import datetime as dt
import hashlib
import json
import os
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(Path.home() / ".claude/skills/ig-post"))
sys.path.insert(0, str(HERE))  # repo copy of post.py wins
import post as P  # noqa: E402

QUEUE = HERE / "queue.json"
LOG = HERE / "autopost.log"
LOCK = HERE / ".lock"
PAUSE = HERE / "PAUSE"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
MIN_GAP = 3        # hours between posts
LATE_LIMIT = 3     # hours late before the slot moves to the next day
MAX_ATTEMPTS = 3
STORY_AFTER = 60   # minutes a story waits after its parent actually went live
FEED = ("reel", "image")   # MIN_GAP applies across reels and photo posts
IMAGE_MAX = 8 * 1024 * 1024


def kind(e):
    return e.get("kind", "reel")


def rp(path):
    """Queue paths are relative to this folder (so the same queue works locally and on GitHub)."""
    p = Path(path)
    return p if p.is_absolute() else HERE / p


def now():
    return dt.datetime.now(IST)


def when(e):
    return dt.datetime.fromisoformat(e["when"]).replace(tzinfo=IST)


def log(msg):
    line = f"{now():%Y-%m-%d %H:%M:%S} {msg}"
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    print(line)


def load():
    return json.load(open(QUEUE, encoding="utf-8"))


def save(q):
    tmp = QUEUE.with_suffix(".tmp")
    json.dump(q, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, QUEUE)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def first_line(text):
    for l in (text or "").splitlines():
        if l.strip():
            return l.strip().lower()
    return ""


def recent_live(uid, tok):
    r = P.call("GET", f"{P.GRAPH}/{uid}/media", tok,
               {"fields": "id,caption,timestamp", "limit": 50})
    return r.get("data", [])


# ------------------------------------------------ "is this photo already on the page?"
# Every photo on the page is shrunk to a 32x32 grey thumbnail and compared pixel by pixel.
# Measured on our 39 posters: a resized/recompressed copy of the same poster differs by <= 0.5,
# the two most alike *different* posters (same template) differ by 5.0. So <= 2.5 = same picture,
# and 2.5-6 is reported as "close" so a person can look.
LIVE_THUMBS = HERE / "live_thumbs.json"   # media id -> [thumb hex, permalink]; each live photo fetched once
SAME_IMAGE = 2.5
CLOSE = 6.0


def thumb(img):
    w, h = img.size
    s = min(w, h)                          # posters are square; centre-crop anything else
    img = img.convert("L").crop(((w - s) // 2, (h - s) // 2, (w + s) // 2, (h + s) // 2))
    return bytes(img.resize((32, 32)).tobytes())


def distance(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def live_photo_thumbs(uid, tok):
    """Thumbnail of every photo on the page: single photos and every carousel slide. Reels are
    skipped (their covers are frames of our own collection reels)."""
    import io
    import urllib.request
    from PIL import Image
    cache = json.load(open(LIVE_THUMBS, encoding="utf-8")) if LIVE_THUMBS.exists() else {}
    url, params = f"{P.GRAPH}/{uid}/media", {
        "fields": "id,media_type,media_url,permalink,children{id,media_type,media_url}", "limit": 100}
    while url:
        r = P.call("GET", url, tok, params)
        for m in r.get("data", []):
            items = [m] if m.get("media_type") == "IMAGE" else [
                c for c in m.get("children", {}).get("data", []) if c.get("media_type") == "IMAGE"]
            for c in items:
                if c["id"] in cache or not c.get("media_url"):
                    continue
                try:
                    with urllib.request.urlopen(c["media_url"], timeout=60) as fh:
                        cache[c["id"]] = [thumb(Image.open(io.BytesIO(fh.read()))).hex(), m.get("permalink")]
                except Exception as ex:
                    print(f"  could not fetch {c['id']}: {ex}")
        url, params = r.get("paging", {}).get("next"), None
    json.dump(cache, open(LIVE_THUMBS, "w", encoding="utf-8"), indent=0)
    return [(bytes.fromhex(t), link) for t, link in cache.values()]


def nearest_live(path, live):
    """(distance, permalink) of the most similar live photo."""
    from PIL import Image
    t = thumb(Image.open(path))
    return min(((distance(t, lt), link or "a live post") for lt, link in live), default=(999, None))


def acquire():
    if LOCK.exists() and time.time() - LOCK.stat().st_mtime < 30 * 60:
        return False
    LOCK.write_text(str(os.getpid()))
    return True


def recover(e, tok):
    """A previous run created/published a container but did not record the result."""
    cid = e.get("container_id")
    if not cid:
        return False
    st = P.call("GET", f"{P.GRAPH}/{cid}", tok, {"fields": "status_code"})
    if st.get("status_code") == "PUBLISHED":
        e["status"] = "posted"
        e["note"] = "recovered: container was already published"
        log(f"{e['id']}: recovered as posted (container {cid})")
        return True
    return False


def run():
    if PAUSE.exists():
        print("paused (PAUSE file present)")
        return
    if not acquire():
        print("another run is active")
        return
    try:
        q = load()
        uid, tok = P.load_env()
        t = now()

        for e in q:
            if e["status"] == "publishing" and recover(e, tok):
                save(q)

        byid = {e["id"]: e for e in q}
        feed_times = [dt.datetime.fromisoformat(e["posted_at"]) for e in q
                      if kind(e) in FEED and e["status"] == "posted" and e.get("posted_at")]
        feed_gap_ok = not feed_times or t - max(feed_times) >= dt.timedelta(hours=MIN_GAP)

        def eligible(e):
            if e["status"] not in ("pending", "publishing") or when(e) > t:
                return False
            if kind(e) in FEED:
                return feed_gap_ok
            parent = byid.get(e.get("after"))          # a story waits for its reel / photo post
            if parent and parent["status"] != "posted":
                return False
            if parent and parent.get("posted_at") and                     t - dt.datetime.fromisoformat(parent["posted_at"]) < dt.timedelta(minutes=STORY_AFTER):
                return False                            # parent went out late: keep the story behind it
            return True

        for e in q:                                     # parent will never post -> neither will its story
            p = byid.get(e.get("after"))
            if kind(e) == "story" and e["status"] == "pending" and p and                     (p["status"].startswith("skipped") or p["status"] == "failed"):
                e["status"] = "skipped-parent"
                log(f"{e['id']}: skipped, its post {p['id']} is {p['status']}")
                save(q)

        # anything too late moves to the same time on the next day that has room for it
        # (feed posts: no other feed post within MIN_GAP), never to a random hour
        for e in sorted([e for e in q if e["status"] == "pending" and kind(e) != "story"
                         and t - when(e) > dt.timedelta(hours=LATE_LIMIT)], key=when):
            late, new = t - when(e), when(e)
            while new + dt.timedelta(hours=LATE_LIMIT) < t or any(
                    o is not e and kind(o) in FEED and o["status"] in ("pending", "publishing")
                    and abs(when(o) - new) < dt.timedelta(hours=MIN_GAP) for o in q):
                new += dt.timedelta(days=1)
            e["when"] = new.strftime("%Y-%m-%dT%H:%M")
            log(f"{e['id']}: missed its slot by {str(late).split('.')[0]}, moved to {e['when']}")
            for s_ in q:                                  # its story keeps its 90-min offset
                if s_.get("after") == e["id"] and s_["status"] == "pending":
                    s_["when"] = (new + dt.timedelta(minutes=90)).strftime("%Y-%m-%dT%H:%M")
            save(q)

        due = sorted([e for e in q if eligible(e)], key=when)
        if not due:
            return
        e = due[0]
        if t - when(e) > dt.timedelta(hours=LATE_LIMIT):  # a story whose post went out long ago
            e["status"] = "skipped-late"
            log(f"{e['id']}: skipped, more than {LATE_LIMIT} h late")
            save(q)
            return

        media = str(rp(e["media"]))
        if not Path(media).exists():
            e["status"] = "failed"
            e["last_error"] = "media file missing"
            log(f"{e['id']}: FAILED, media file missing: {media}")
            save(q)
            return
        digest = sha(media)
        if any(o.get("sha256") == digest and o["status"] == "posted" for o in q if o is not e):
            e["status"] = "skipped-duplicate"
            log(f"{e['id']}: skipped, same file already posted")
            save(q)
            return
        is_story = kind(e) == "story"
        caption = "" if is_story else rp(e["caption_file"]).read_text(encoding="utf-8").strip()
        fl = first_line(caption)
        live = [] if is_story else recent_live(uid, tok)
        if fl and any(first_line(m.get("caption")) == fl for m in live):
            e["status"] = "skipped-duplicate"
            log(f"{e['id']}: skipped, a live post already has this caption")
            save(q)
            return
        if kind(e) == "image":
            d, dup = nearest_live(media, live_photo_thumbs(uid, tok))
            if d <= SAME_IMAGE:
                e["status"] = "skipped-duplicate"
                e["note"] = f"same picture already on the page: {dup}"
                log(f"{e['id']}: skipped, this poster is already on the page ({dup})")
                save(q)
                return

        vp, _, size = probe_image(e, media) if kind(e) == "image" else P.probe_video(media, kind(e))
        cp, _ = ([], []) if is_story else P.lint_caption(caption)
        if vp + cp:
            e["status"] = "failed"
            e["last_error"] = "; ".join(vp + cp)
            log(f"{e['id']}: FAILED validation: {e['last_error']}")
            save(q)
            return

        log(f"{e['id']}: posting {Path(media).name}")
        e["status"] = "publishing"
        e["attempts"] = e.get("attempts", 0) + 1
        e["sha256"] = digest
        save(q)
        try:
            if is_story:
                params = {"media_type": "STORIES", "upload_type": "resumable"}
            elif kind(e) == "image":
                params = {"image_url": e["image_url"], "caption": caption}
                if e.get("alt_text"):
                    params["alt_text"] = e["alt_text"]
            else:
                params = {"media_type": "REELS", "upload_type": "resumable", "caption": caption}
            if e.get("ai_label"):
                params["is_ai_generated"] = "true"
            if e.get("location_id"):
                params["location_id"] = e["location_id"]
            cid = P.call("POST", f"{P.GRAPH}/{uid}/media", tok, params)["id"]
            e["container_id"] = cid
            save(q)
            if kind(e) != "image":
                P.upload_video(cid, tok, media, size)
            P.wait_ready(cid, tok)
            mid, info = P.publish(uid, tok, cid)
        except Exception as ex:
            e["last_error"] = str(ex)[:300]
            e.pop("container_id", None)
            e["status"] = "failed" if e["attempts"] >= MAX_ATTEMPTS else "pending"
            log(f"{e['id']}: attempt {e['attempts']} failed: {e['last_error']}")
            save(q)
            return
        e.update(status="posted", media_id=mid, permalink=info.get("permalink"),
                 posted_at=now().isoformat(timespec="seconds"))
        save(q)
        P.log_post(kind(e), media, caption, mid, info.get("permalink"))
        log(f"{e['id']}: POSTED {info.get('permalink')}")
        if kind(e) in FEED and not e.get("no_facebook"):
            crosspost_facebook(e, tok, media, caption)
            save(q)
    except Exception:
        log("run crashed:\n" + traceback.format_exc())
    finally:
        LOCK.unlink(missing_ok=True)


def probe_image(e, path):
    """(problems, notes, size) for a photo post: local JPEG <= 8 MB and a public https URL."""
    problems = []
    size = os.path.getsize(path)
    if size > IMAGE_MAX:
        problems.append(f"image is {size/1048576:.1f} MB, limit is 8 MB")
    if not path.lower().endswith((".jpg", ".jpeg")):
        problems.append("image must be a JPEG")
    if not str(e.get("image_url", "")).startswith("https://"):
        problems.append("image_url must be a public https:// URL")
    return problems, [f"{Path(path).name}, {size/1024:.0f} KB"], size


# ------------------------------------------------------------------ cloud daemon
STATE_FILES = ["queue.json", "autopost.log", "posts.log.md", "live_thumbs.json"]
WAITING = ("pending", "publishing")


def git(*args, check=False):
    import subprocess
    return subprocess.run(["git", *args], cwd=HERE, capture_output=True, text=True, check=check)


def sync():
    """Pick up edits pushed while we wait (new items, PAUSE, re-plans)."""
    r = git("pull", "--rebase", "-q")
    if r.returncode:
        print("git pull failed:", r.stderr.strip()[:300])


def push_state(msg="autopost: update queue state"):
    for f in STATE_FILES:
        if (HERE / f).exists():
            git("add", f)
    if git("diff", "--cached", "--quiet").returncode == 0:
        return
    git("commit", "-q", "-m", msg)
    for _ in range(5):
        if git("push", "-q").returncode == 0:
            return
        git("pull", "--rebase", "-q")
        time.sleep(5)
    log("could not push queue state after 5 tries")


def next_due():
    ts = [when(e) for e in load() if e["status"] in WAITING]
    return min(ts) if ts else None


def daemon(minutes):
    """Stay up for `minutes`, posting each item at its exact minute. GitHub Actions runs this;
    the workflow starts the next daemon when this one ends, so the chain covers the whole day."""
    end = time.time() + minutes * 60
    print(f"daemon up until {dt.datetime.fromtimestamp(end, IST):%H:%M} IST")
    while time.time() < end:
        sync()
        nd = next_due()
        if nd and nd <= now():
            before = QUEUE.read_bytes()
            run()
            push_state()
            if QUEUE.read_bytes() != before:
                continue                     # something happened: look again right away
            wait = 120                       # due but held back (3 h gap, story waiting for its post)
        else:
            wait = 300 if not nd else max(20, min(300, (nd - now()).total_seconds()))
        time.sleep(max(1, min(wait, end - time.time())))
    push_state()
    print("daemon done")


def dupcheck():
    """Mark every pending photo post that is already on the page as skipped-duplicate."""
    q = load()
    uid, tok = P.load_env()
    live = live_photo_thumbs(uid, tok)
    print(f"{len(live)} photos on the page checked")
    hits = 0
    for e in q:
        if kind(e) != "image" or e["status"] != "pending":
            continue
        d, dup = nearest_live(str(rp(e["media"])), live)
        if d <= SAME_IMAGE:
            hits += 1
            e["status"] = "skipped-duplicate"
            e["note"] = f"same picture already on the page: {dup}"
            log(f"{e['id']}: skipped, this poster is already on the page ({dup})")
        elif d <= CLOSE:
            print(f"CLOSE {e['id']}  distance {d:.1f} to {dup}  (posted anyway; check by eye)")
        else:
            print(f"new   {e['id']}  (nearest live photo {d:.1f} away)")
    save(q)
    print(f"{hits} duplicate(s) removed from the schedule")


def crosspost_facebook(e, tok, media, caption):
    """Instagram already succeeded; Facebook is a bonus and never blocks or retries IG."""
    import fb
    try:
        if kind(e) == "reel":
            fid, link = fb.post_reel(tok, media, caption)
        else:
            fid, link = fb.post_photo(tok, e["image_url"], caption)
        e.update(fb_status="posted", fb_id=fid, fb_link=link)
        log(f"{e['id']}: FACEBOOK {link}")
    except Exception as ex:
        e.update(fb_status="failed", fb_error=str(ex)[:300])
        log(f"{e['id']}: facebook failed: {str(ex)[:200]}")


def status():
    q = load()
    for e in sorted(q, key=when):
        extra = e.get("permalink") or e.get("last_error") or ""
        print(f"{e['when']}  {e['status']:<17} {e['id']:<16} {Path(e['media']).name:<45} {extra}")
    if PAUSE.exists():
        print("\nPAUSED (delete the PAUSE file to resume)")


def validate():
    bad = 0
    for e in sorted(load(), key=when):
        if e["status"] == "posted":
            print(f"--  {e['id']:<16} already posted: {e.get('permalink')}")
            continue
        m = str(rp(e["media"]))
        vp, vn, _ = probe_image(e, m) if kind(e) == "image" else P.probe_video(m, kind(e))
        if kind(e) == "story":
            cp, cn = [], [f"story after {e.get('after')}"]
        else:
            cp, cn = P.lint_caption(rp(e["caption_file"]).read_text(encoding="utf-8"))
        flag = "OK " if not vp + cp else "BAD"
        bad += bool(vp + cp)
        print(f"{flag} {e['id']:<16} {vn[-1]:<45} {cn[-1]}  {'; '.join(vp + cp)}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "daemon":
        daemon(float(sys.argv[2]) if len(sys.argv) > 2 else 330)
    else:
        {"run": run, "status": status, "validate": validate, "dupcheck": dupcheck}[cmd]()
