"""Cross-post to the Facebook Page (SM Sports And Trophy House) right after Instagram.

Reels -> Page Reel (video_reels API, file uploaded from the repo).
Photo posts -> Page photo (Facebook fetches the same public image URL).
Stories are not cross-posted.
The Page token is derived at run time from the system-user token in IG_ACCESS_TOKEN.
"""
import os

import post as P

RUPLOAD_VIDEO = f"https://rupload.facebook.com/video-upload/{P.API}"


def page_token(user_tok):
    acc = P.call("GET", f"{P.GRAPH}/me/accounts", user_tok, {"fields": "id,name,access_token"})
    pages = acc.get("data", [])
    if not pages:
        raise P.IGError("token has no Facebook Page")
    pid = os.environ.get("FB_PAGE_ID")
    pg = next((p for p in pages if p["id"] == pid), pages[0])
    return pg["id"], pg["access_token"]


def post_reel(user_tok, path, caption):
    pid, ptok = page_token(user_tok)
    start = P.call("POST", f"{P.GRAPH}/{pid}/video_reels", ptok, {"upload_phase": "start"})
    vid = start["video_id"]
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        res = P.call("POST", f"{RUPLOAD_VIDEO}/{vid}", ptok, data=fh.read(), timeout=900,
                     headers={"offset": "0", "file_size": str(size)})
    if not res.get("success", True):
        raise P.IGError(f"facebook upload failed: {res}")
    P.call("POST", f"{P.GRAPH}/{pid}/video_reels", ptok,
           {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
            "description": caption})
    return vid, f"https://www.facebook.com/reel/{vid}"


def post_photo(user_tok, image_url, caption):
    pid, ptok = page_token(user_tok)
    r = P.call("POST", f"{P.GRAPH}/{pid}/photos", ptok, {"url": image_url, "message": caption})
    post_id = r.get("post_id") or r.get("id")
    return post_id, f"https://www.facebook.com/{post_id}"
