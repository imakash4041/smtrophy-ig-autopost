#!/usr/bin/env python3
"""
post.py - publish a finished reel, story or image to the shop's Instagram
through the official Graph API.

Dry run by default: every command validates the file and the caption and
prints exactly what would go out. Nothing is published unless --yes is given.

Credentials come from ~/.claude/instagram/.env:
    IG_USER_ID=...
    IG_ACCESS_TOKEN=...
The token is never printed.

Usage
  python post.py check
  python post.py reel  --video reel.mp4 --caption-file caption.txt [--thumb-offset 1500]
                       [--cover-url URL] [--ai-label] [--collab user1,user2] [--yes]
  python post.py story --video story.mp4 [--yes]
  python post.py story --image-url https://.../story.jpg [--yes]
  python post.py image --image-url https://.../post.jpg --caption-file caption.txt
                       [--alt "alt text"] [--ai-label] [--yes]
  python post.py fixvideo --video in.mp4 --out out.mp4   # re-encode to Instagram spec

Images must be at a public https URL (Meta fetches them itself); only video
can be uploaded straight from this computer.
"""

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

API = os.environ.get("IG_API_VERSION", "v23.0")
GRAPH = f"https://graph.facebook.com/{API}"
RUPLOAD = f"https://rupload.facebook.com/ig-api-upload/{API}"
HOME = os.environ.get("IG_HOME") or os.path.expanduser("~/.claude/instagram")
ENV_FILE = os.path.join(HOME, ".env")
LOG_FILE = os.path.join(HOME, "posts.log.md")

POLL_EVERY = 15          # seconds between status checks
POLL_MAX = 10 * 60       # give up after this many seconds


class IGError(Exception):
    pass


# --------------------------------------------------------------- plumbing

def load_env():
    # In the cloud (GitHub Actions) credentials come from environment variables / secrets.
    if os.environ.get("IG_USER_ID") and os.environ.get("IG_ACCESS_TOKEN"):
        return os.environ["IG_USER_ID"].strip(), os.environ["IG_ACCESS_TOKEN"].strip()
    if not os.path.exists(ENV_FILE):
        raise IGError(f"No credentials file at {ENV_FILE}")
    env = {}
    with open(ENV_FILE, encoding="utf-8-sig") as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    uid, tok = env.get("IG_USER_ID"), env.get("IG_ACCESS_TOKEN")
    if not uid or not tok:
        raise IGError("IG_USER_ID or IG_ACCESS_TOKEN missing from .env")
    return uid, tok


def _scrub(text, token):
    return text.replace(token, "<token>") if token else text


def call(method, url, token, params=None, data=None, headers=None, timeout=120):
    params = dict(params or {})
    hdrs = {"Authorization": f"OAuth {token}"}
    hdrs.update(headers or {})
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        try:
            err = json.loads(body)
            err = err.get("error") or err.get("debug_info") or err
            msg = err.get("error_user_msg") or err.get("message") or body
            code = err.get("code", "")
            sub = err.get("error_subcode", "")
            raise IGError(_scrub(f"HTTP {e.code}: {msg} (code {code} {sub})".strip(), token))
        except ValueError:
            raise IGError(_scrub(f"HTTP {e.code}: {body[:400]}", token))
    except urllib.error.URLError as e:
        raise IGError(f"Network error: {e.reason}")


# ------------------------------------------------------------- validation

def lint_caption(text):
    problems, notes = [], []
    if len(text) > 2200:
        problems.append(f"caption is {len(text)} chars, limit is 2200")
    tags = re.findall(r"(?<!\w)#\w+", text)
    mentions = re.findall(r"(?<!\w)@[\w.]+", text)
    if len(tags) > 5:
        problems.append(f"{len(tags)} hashtags; Instagram allows 5 per post since Dec 2025")
    if len(mentions) > 20:
        problems.append(f"{len(mentions)} @mentions, limit is 20")
    first = text.strip().splitlines()[0] if text.strip() else ""
    if len(first) > 125:
        notes.append("first line is past ~125 chars, so it gets cut by '... more'")
    notes.append(f"{len(text)} chars, {len(tags)} hashtags, {len(mentions)} mentions")
    return problems, notes


def probe_video(path, kind):
    """Return (problems, notes) for a video against Instagram's spec."""
    problems, notes = [], []
    size = os.path.getsize(path)
    max_mb = 300 if kind == "reel" else 100
    if size > max_mb * 1024 * 1024:
        problems.append(f"file is {size/1048576:.0f} MB, limit is {max_mb} MB")
    if not path.lower().endswith((".mp4", ".mov")):
        problems.append("must be .mp4 or .mov")
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        notes.append("ffprobe not found; skipped codec checks")
        return problems, notes, size
    out = subprocess.run(
        [ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
        capture_output=True, text=True)
    if out.returncode != 0:
        problems.append("ffprobe could not read the file")
        return problems, notes, size
    info = json.loads(out.stdout)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"].get("duration", 0))
    if not v:
        problems.append("no video stream")
        return problems, notes, size
    w, h = int(v["width"]), int(v["height"])
    num, den = (v.get("avg_frame_rate") or "0/1").split("/")
    fps = float(num) / float(den) if float(den) else 0
    lo, hi = (3, 900) if kind == "reel" else (3, 60)
    if not lo <= dur <= hi:
        problems.append(f"duration {dur:.1f}s, must be {lo}-{hi}s")
    if v["codec_name"] not in ("h264", "hevc"):
        problems.append(f"video codec {v['codec_name']}, needs h264 or hevc (run fixvideo)")
    if v.get("pix_fmt") not in ("yuv420p", "yuvj420p", None):
        problems.append(f"pixel format {v.get('pix_fmt')}, needs yuv420p (run fixvideo)")
    if max(w, h) > 1920 and w > 1920:
        problems.append(f"width {w}px, max 1920 (run fixvideo)")
    if fps and not 23 <= fps <= 60.5:
        problems.append(f"{fps:.2f} fps, must be 23-60 (run fixvideo)")
    if a and a["codec_name"] != "aac":
        problems.append(f"audio codec {a['codec_name']}, needs aac (run fixvideo)")
    if a and int(a.get("sample_rate", 0)) > 48000:
        problems.append(f"audio {a['sample_rate']} Hz, max 48000 (run fixvideo)")
    if abs(w / h - 9 / 16) > 0.02:
        notes.append(f"aspect {w}x{h} is not 9:16; it will post but may be cropped in the feed")
    br = float(info["format"].get("bit_rate") or 0)
    if br > 25_000_000:
        problems.append(f"bitrate {br/1e6:.0f} Mbps, max 25 (run fixvideo)")
    if not a:
        notes.append("no audio track")
    notes.append(f"{w}x{h}, {fps:.0f} fps, {dur:.1f}s, {v['codec_name']}"
                 + (f" + {a['codec_name']}" if a else "") + f", {size/1048576:.1f} MB")
    return problems, notes, size


def fixvideo(src, dst):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise IGError("ffmpeg not found")
    cmd = [ffmpeg, "-y", "-i", src,
           "-vf", "scale='min(1080,iw)':-2:flags=lanczos,fps=30,format=yuv420p",
           "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-crf", "19",
           "-maxrate", "20M", "-bufsize", "40M", "-g", "60", "-keyint_min", "60",
           "-sc_threshold", "0",
           "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
           "-movflags", "+faststart", dst]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise IGError("ffmpeg failed:\n" + r.stderr[-1500:])
    print(f"wrote {dst}")


# -------------------------------------------------------------- publishing

def wait_ready(cid, token):
    start = time.time()
    while True:
        st = call("GET", f"{GRAPH}/{cid}", token, {"fields": "status_code,status"})
        code = st.get("status_code")
        print(f"  container {code}  ({int(time.time()-start)}s)")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise IGError(f"Instagram rejected the media: {st.get('status')}")
        if time.time() - start > POLL_MAX:
            raise IGError(f"still processing after {POLL_MAX//60} min; container {cid}")
        time.sleep(POLL_EVERY)


def upload_video(cid, token, path, size):
    print(f"  uploading {size/1048576:.1f} MB ...")
    with open(path, "rb") as fh:
        data = fh.read()
    res = call("POST", f"{RUPLOAD}/{cid}", token, data=data, timeout=900,
               headers={"offset": "0", "file_size": str(size),
                        "Content-Type": "application/octet-stream"})
    if not res.get("success", True):
        raise IGError(f"upload failed: {res}")


def publish(uid, token, cid):
    res = call("POST", f"{GRAPH}/{uid}/media_publish", token, {"creation_id": cid})
    mid = res["id"]
    try:
        info = call("GET", f"{GRAPH}/{mid}", token,
                    {"fields": "permalink,media_product_type,timestamp"})
    except IGError:
        info = {}
    return mid, info


def log_post(kind, src, caption, mid, link):
    os.makedirs(HOME, exist_ok=True)
    first = (caption or "").strip().splitlines()[0][:100] if caption else ""
    new = not os.path.exists(LOG_FILE)
    with open(LOG_FILE, "a", encoding="utf-8") as fh:
        if new:
            fh.write("| date | type | media id | link | file | first line |\n"
                     "|---|---|---|---|---|---|\n")
        fh.write(f"| {dt.datetime.now():%Y-%m-%d %H:%M} | {kind} | {mid} | {link or ''} "
                 f"| {os.path.basename(src or '')} | {first.replace('|', '/')} |\n")


# ---------------------------------------------------------------- commands

def read_caption(args):
    if getattr(args, "caption_file", None):
        with open(args.caption_file, encoding="utf-8-sig") as fh:
            return fh.read().strip()
    return getattr(args, "caption", None) or ""


def preview(title, rows, problems, notes):
    print(f"\n{title}\n" + "=" * 64)
    for k, v in rows:
        if v not in (None, "", False):
            print(f"  {k:<13} {v}")
    for n in notes:
        print(f"  note          {n}")
    for p in problems:
        print(f"  PROBLEM       {p}")
    print("-" * 64)


def cmd_check(args):
    uid, tok = load_env()
    me = call("GET", f"{GRAPH}/{uid}", tok,
              {"fields": "username,name,followers_count,media_count"})
    lim = call("GET", f"{GRAPH}/{uid}/content_publishing_limit", tok,
               {"fields": "config,quota_usage"})["data"][0]
    print(f"connected   @{me['username']}  ({me.get('followers_count')} followers, "
          f"{me.get('media_count')} posts)")
    print(f"quota       {lim['quota_usage']} of {lim['config']['quota_total']} "
          f"posts used in the last 24h")
    print(f"api         {API}")


def cmd_reel(args):
    uid, tok = load_env()
    cap = read_caption(args)
    vp, vn, size = probe_video(args.video, "reel")
    cp, cn = lint_caption(cap)
    preview("REEL", [("account", uid), ("video", os.path.abspath(args.video)),
                     ("cover", args.cover_url or (f"frame at {args.thumb_offset} ms"
                                                  if args.thumb_offset else "first frame")),
                     ("AI label", "yes" if args.ai_label else "no"),
                     ("location", args.location_id),
                     ("collaborators", args.collab),
                     ("caption", "\n" + "\n".join("      | " + l for l in cap.splitlines()))],
            vp + cp, vn + cn)
    if vp + cp:
        raise IGError("fix the problems above before posting")
    if not args.yes:
        print("DRY RUN. Nothing was posted. Re-run with --yes to publish.")
        return
    params = {"media_type": "REELS", "upload_type": "resumable"}
    if cap:
        params["caption"] = cap
    if args.cover_url:
        params["cover_url"] = args.cover_url
    if args.thumb_offset:
        params["thumb_offset"] = str(args.thumb_offset)
    if args.ai_label:
        params["is_ai_generated"] = "true"
    if args.location_id:
        params["location_id"] = args.location_id
    if args.collab:
        params["collaborators"] = json.dumps([c.strip().lstrip("@") for c in args.collab.split(",")])
    print("publishing ...")
    cid = call("POST", f"{GRAPH}/{uid}/media", tok, params)["id"]
    upload_video(cid, tok, args.video, size)
    wait_ready(cid, tok)
    mid, info = publish(uid, tok, cid)
    log_post("reel", args.video, cap, mid, info.get("permalink"))
    print(f"POSTED  media {mid}  {info.get('permalink', '')}")


def cmd_story(args):
    uid, tok = load_env()
    if bool(args.video) == bool(args.image_url):
        raise IGError("give exactly one of --video or --image-url")
    if args.video:
        vp, vn, size = probe_video(args.video, "story")
    else:
        vp, vn, size = [], ["image must be a public JPEG, 9:16 recommended, max 8 MB"], 0
    preview("STORY", [("account", uid),
                      ("media", os.path.abspath(args.video) if args.video else args.image_url),
                      ("AI label", "yes" if args.ai_label else "no")], vp, vn)
    if vp:
        raise IGError("fix the problems above before posting")
    if not args.yes:
        print("DRY RUN. Nothing was posted. Re-run with --yes to publish.")
        return
    params = {"media_type": "STORIES"}
    if args.ai_label:
        params["is_ai_generated"] = "true"
    print("publishing ...")
    if args.video:
        params["upload_type"] = "resumable"
        cid = call("POST", f"{GRAPH}/{uid}/media", tok, params)["id"]
        upload_video(cid, tok, args.video, size)
    else:
        params["image_url"] = args.image_url
        cid = call("POST", f"{GRAPH}/{uid}/media", tok, params)["id"]
    wait_ready(cid, tok)
    mid, info = publish(uid, tok, cid)
    log_post("story", args.video or args.image_url, "", mid, info.get("permalink"))
    print(f"POSTED  story {mid}  {info.get('permalink', '')}")


def cmd_image(args):
    uid, tok = load_env()
    cap = read_caption(args)
    cp, cn = lint_caption(cap)
    if not args.image_url.lower().startswith("https://"):
        cp.append("image must be a public https:// URL")
    cn.append("JPEG only, max 8 MB, aspect 4:5 to 1.91:1")
    preview("IMAGE POST", [("account", uid), ("image", args.image_url),
                           ("alt text", args.alt), ("AI label", "yes" if args.ai_label else "no"),
                           ("caption", "\n" + "\n".join("      | " + l for l in cap.splitlines()))],
            cp, cn)
    if cp:
        raise IGError("fix the problems above before posting")
    if not args.yes:
        print("DRY RUN. Nothing was posted. Re-run with --yes to publish.")
        return
    params = {"image_url": args.image_url}
    if cap:
        params["caption"] = cap
    if args.alt:
        params["alt_text"] = args.alt
    if args.ai_label:
        params["is_ai_generated"] = "true"
    print("publishing ...")
    cid = call("POST", f"{GRAPH}/{uid}/media", tok, params)["id"]
    wait_ready(cid, tok)
    mid, info = publish(uid, tok, cid)
    log_post("image", args.image_url, cap, mid, info.get("permalink"))
    print(f"POSTED  media {mid}  {info.get('permalink', '')}")


def main():
    ap = argparse.ArgumentParser(description="Publish to Instagram (dry run unless --yes).")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check", help="verify the connection and show the posting quota")

    r = sub.add_parser("reel")
    r.add_argument("--video", required=True)
    r.add_argument("--caption-file")
    r.add_argument("--caption")
    r.add_argument("--cover-url", help="public JPEG to use as the cover")
    r.add_argument("--thumb-offset", type=int, help="cover frame, in milliseconds")
    r.add_argument("--collab", help="up to 3 collaborator usernames, comma separated")
    r.add_argument("--location-id", help="Facebook place page ID (Bhor = 571001013008601)")
    r.add_argument("--ai-label", action="store_true")
    r.add_argument("--yes", action="store_true")

    s = sub.add_parser("story")
    s.add_argument("--video")
    s.add_argument("--image-url")
    s.add_argument("--ai-label", action="store_true")
    s.add_argument("--yes", action="store_true")

    i = sub.add_parser("image")
    i.add_argument("--image-url", required=True)
    i.add_argument("--caption-file")
    i.add_argument("--caption")
    i.add_argument("--alt")
    i.add_argument("--ai-label", action="store_true")
    i.add_argument("--yes", action="store_true")

    f = sub.add_parser("fixvideo", help="re-encode a video to Instagram's spec")
    f.add_argument("--video", required=True)
    f.add_argument("--out", required=True)

    args = ap.parse_args()
    try:
        if args.cmd == "fixvideo":
            fixvideo(args.video, args.out)
        else:
            {"check": cmd_check, "reel": cmd_reel, "story": cmd_story,
             "image": cmd_image}[args.cmd](args)
    except IGError as e:
        print(f"\nERROR  {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
