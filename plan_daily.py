"""Daily plan (owner's rule, 7 Dec 2026):
    13:00 IST  photo post   -> a poster from today's collection
    19:00 IST  reel         -> that collection's reel (same theme, same day)
    photo story 90 min after the photo (14:30); reel stories stay manual.

Reels go in their existing order, one a day. A day whose reel is a single-product video reel
(V-*, no posters of its own) gets a poster from a collection already shown, so nothing is
previewed before its reel. When the reels run out, photos keep going at 13:00 daily, rotating
collections. Captions and story files are not touched, only dates/times.

  python plan_daily.py            # re-plan every pending item from today (if before 12:30) or tomorrow
"""
import datetime as dt
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUEUE = HERE / "queue.json"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
PHOTO, REEL, STORY_AFTER = "13:00", "19:00", 90


def main():
    q = json.load(open(QUEUE, encoding="utf-8"))
    kind = lambda e: e.get("kind", "reel")
    reels = sorted([e for e in q if kind(e) == "reel" and e["status"] == "pending"], key=lambda e: e["when"])
    photos = [e for e in q if kind(e) == "image" and e["status"] == "pending"]
    by_coll = {}
    for p in sorted(photos, key=lambda e: e["id"]):            # P-A1, P-A2 ... in poster order
        by_coll.setdefault(p["collection"], []).append(p)

    now = dt.datetime.now(IST)
    day = now.date() if now.strftime("%H:%M") < "12:30" else now.date() + dt.timedelta(days=1)
    shown, last, plan = [], None, []
    while reels or any(by_coll.values()):
        reel = reels.pop(0) if reels else None
        coll = reel["id"] if reel and reel["id"] in by_coll else None
        if not (coll and by_coll[coll]):                         # video reel / collection used up
            pool = [c for c in shown if by_coll.get(c)] or [c for c in by_coll if by_coll[c]]
            pool = [c for c in pool if c != last] or pool
            coll = max(pool, key=lambda c: len(by_coll[c])) if pool else None
        if coll:
            photo = by_coll[coll].pop(0)
            photo["when"] = f"{day}T{PHOTO}"
            plan.append((photo["when"], "photo", photo["id"]))
            last = coll
        if reel:
            reel["when"] = f"{day}T{REEL}"
            plan.append((reel["when"], "reel ", reel["id"]))
            if reel["id"] in by_coll:
                shown.append(reel["id"])
        day += dt.timedelta(days=1)

    byid = {e["id"]: e for e in q}
    for s in q:                                                  # stories follow their post
        p = byid.get(s.get("after"))
        if kind(s) == "story" and p and s["status"] in ("pending", "manual") and p["status"] == "pending":
            s["when"] = (dt.datetime.fromisoformat(p["when"]) + dt.timedelta(minutes=STORY_AFTER)).strftime("%Y-%m-%dT%H:%M")
    json.dump(q, open(QUEUE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for w, k, i in plan:
        print(w, k, i)


if __name__ == "__main__":
    main()
