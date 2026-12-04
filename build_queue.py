"""Build specs, captions and queue.json for the December 2026 batch.

Caption rules (see STRATEGY.md):
  * line 1 = keyword + place + hook, under 125 chars (Instagram cuts the rest, Google
    uses it like a meta description)
  * one plain-language local SEO sentence (what we sell + towns we serve), English + Marathi
  * exactly 5 hashtags (Instagram's limit since Dec 2025): 2 topical + #trophyshop + #pune +
    one rotating town tag
  * location tag: Bhor (Facebook place 571001013008601), set via location_id
"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\akash\Desktop\smtrophyhouse-instagram-posts")
Q = ROOT / "_autopost"
P = ROOT / "Posts"

LOCATION_BHOR = "571001013008601"
CONTACT = ("📍 SM Sports And Trophy House, Kapurhol, Near Bhor Phata, Pune\n"
           "📞 +91 98213 63548 / +91 97684 62417")
# Target areas = the Boost audience (pin codes 411014 411025 411038 411046 411048 412205
# 412206 412212 415523 + Shirwal, Khandala, Wai, Satara). Each post speaks to one cluster,
# rotating, so over a week every area is named in captions and hashtags.
CLUSTERS = [
    dict(towns="Kondhwa, NIBM, Katraj and Ambegaon", tag="#kondhwa", pin="Kondhwa · NIBM · Katraj"),
    dict(towns="Bhor, Kapurhol, Nasrapur and Bhatghar", tag="#bhor", pin="Bhor · Kapurhol · Nasrapur"),
    dict(towns="Shirwal, Khandala, Wai and Satara", tag="#shirwal", pin="Shirwal · Khandala · Wai"),
    dict(towns="Kothrud, Viman Nagar and Wadgaon Sheri", tag="#kothrud", pin="Kothrud · Viman Nagar"),
    dict(towns="Velhe, Khanapur, Donje and Sinhagad Road", tag="#velhe", pin="Velhe · Sinhagad Road"),
    dict(towns="Katraj, Ambegaon and Kondhwa", tag="#katraj", pin="Katraj · Ambegaon · Kondhwa"),
    dict(towns="Wai, Satara, Lonand and Phaltan", tag="#satara", pin="Satara · Wai · Lonand"),
]
HOME_CLUSTER = CLUSTERS[1]
# the Steel Cup reel went live early (4 Dec) with an older caption; its story uses the home
# cluster and takes the now-empty Sat 5 Dec 19:00 slot
POSTED_BEFORE_CLUSTERS = {"V-steel-mosaic"}
STORY_WHEN_OVERRIDE = {"V-steel-mosaic": "2026-12-05T19:00"}
SEO_EN = ("Trophy shop in Kapurhol near Bhor Phata, on the Pune–Satara highway: tournament "
          "trophies and cups with custom engraving, bulk rates for cricket tournaments, school "
          "sports days and corporate awards. Orders from {towns}, plus all of Pune.")
SEO_MR = "पुणे, भोर, शिरवळ, सातारा भागातील ट्रॉफी शॉप 🏆 क्रिकेट ट्रॉफी, कप आणि बक्षिसे — योग्य दरात."


GROUPS = {
    "A-cricket": dict(
        hook="4 CRICKET TROPHIES",
        files=["image-1788439826257.png", "WhatsApp Image 2026-12-04 at 8.07.54 PM (1).jpeg",
               "WhatsApp Image 2026-12-04 at 8.07.53 PM (2).jpeg", "1076-batsman-cup.png"],
        names=["Cricket Cup", "Cricket 1076", "Cricket 1077", "Batsman 1076"],
        line="Cricket trophies in Pune 🏏 4 new designs for your next tournament. Which one would you pick?",
        tags=["#crickettrophy", "#punecricket"]),
    "B-league": dict(
        hook="LEAGUE TROPHIES",
        files=["1081-cricket-trophy.png", "ss-cup.png", "1052-sport-tower.png", "hunter-cup.png"],
        names=["Cricket Championship 1081 (set of 6)", "SS Cup", "Sport Tower", "Hunter Cup"],
        line="Box cricket & premier league trophies near Bhor 🏆 Winner ki trophy ithe milel!",
        tags=["#boxcricket", "#tournamenttrophy"]),
    "C-crown": dict(
        hook="THE CROWN SERIES",
        files=["462-crown-globe-cup.png", "image-1788439793686.png",
               "1002-engraved-crown-cup.png", "image-1787827776463.png"],
        names=["Crown 462", "Crown 461 (set of 5)", "Engraved Crown Cup", "Eagle Crown Cup"],
        line="Crown trophies in Pune 👑 Winner la crown dya. 4 crown-top cups, which is yours?",
        tags=["#crowntrophy", "#tournamenttrophy"]),
    "D-royal": dict(
        hook="ROYAL COLLECTION",
        files=["crown-cup-tall.png", "774-crown-cup-logo.png", "ruby-crown-trophy.png",
               "image-1788426125790.png"],
        names=["Royal Crown Cup (up to 52\")", "Royal Crest (your logo on the base)",
               "Ruby Crown", "King Cup"],
        line="Big award trophies for annual functions in Pune 👑 The Royal Collection, 4 statement pieces.",
        tags=["#corporateawards", "#annualfunction"]),
    "E-glitter": dict(
        hook="4 GLITTER CUPS",
        files=["1062-sparkle-cup.png", "1103-glitter-cup.png", "1087-glitter-cup.png",
               "1117-glitter-cup.png"],
        names=["Sparkle Cup", "Glitter 1103", "Glitter 1087", "Glitter 1117"],
        line="School sports day trophies in Pune ✨ 4 glitter cups that shine on stage.",
        tags=["#sportsday", "#schooltrophy"]),
    "F-gold": dict(
        hook="GOLD CLASSICS",
        files=["1074.png", "Imperial cup.png", "spin-cup.png", "image-1788515934995.png"],
        names=["Regal 1074", "Imperial Cup", "Spin", "Amber Cup (set of 4)"],
        line="Gold trophy cups near Bhor & Saswad 🏆 4 classics for any tournament or prize distribution.",
        tags=["#goldtrophy", "#prizedistribution"]),
    "G-silver": dict(
        hook="SILVER & STEEL",
        files=["oryx-cup.png", "WhatsApp Image 2026-12-04 at 8.07.54 PM.jpeg",
               "image-1788517575657.png", "image-1788436777461.png"],
        names=["Oryx Cup (up to 48\")", "Spiral Trophy (up to 3'4\")", "Marble Cup", "Spire Cup"],
        line="Silver & steel trophies in Pune 🥈 Gold sodun kahi vegla pahije? 4 designs.",
        tags=["#steeltrophy", "#silvertrophy"]),
    "H-tall": dict(
        hook="BIG TROPHIES",
        files=["image-1788423775101.png", "WhatsApp Image 2026-12-04 at 8.07.53 PM.jpeg",
               "WhatsApp Image 2026-12-04 at 8.08.01 PM.jpeg", "eiffel-tower-small-trophy.png"],
        names=["Jhaalar Cup (up to 62\")", "Kohinoor Cup (up to 2'6\")", "Omega Cup (up to 40\")",
               "Small Eiffel Tower"],
        line="Big final-match trophies in Pune 💪 4 tall trophies, the Jhaalar Cup goes up to 62\"!",
        tags=["#bigtrophy", "#tournamenttrophy"]),
    "I-modern": dict(
        hook="MODERN DESIGNS",
        files=["BA Apex Cup .png", "Blade.png", "image-1788438469096.png", "image-1788783512500.png"],
        names=["Apex Cup (set of 4)", "Blade Cup", "AFC Cup", "Star Cage"],
        line="Modern trophy designs in Pune ⚡ Sharp, different, new. 4 designs to choose from.",
        tags=["#moderntrophy", "#corporateawards"]),
    "J-mix": dict(
        hook="3 NEW DESIGNS",
        files=["807-mozaic-cup.png", "901-champions-cup.png", "fairy-cup.png"],
        names=["Mozaic 807", "Champions 901 (set of 6)", "Fairy Cup"],
        line="New trophy arrivals at our Kapurhol shop 🏆 3 designs just landed. Konti avadli?",
        tags=["#newarrivals", "#championstrophy"]),
}

VIDEOS = {
    "V-steel-mosaic": dict(
        line="Navin model aala! 🔥 Gold Mosaic Cup + full steel cup set of 4, now at our Kapurhol shop.",
        body="Shop madhe yeun bagha, kiva DM kara for price & bulk orders.",
        tags=["#steeltrophy", "#crickettrophy"]),
    "V-big3d": dict(
        line="Big 3D Cup 🏆 premium steel tournament trophy in Pune, tiered crown lid, set of 4.",
        body="Winner, Runner-up and Man of the Match in one matching design.\n"
             "💬 DM or WhatsApp for price & bulk quotes. Save this for your next tournament 🔖",
        tags=["#steeltrophy", "#tournamenttrophy"]),
    "V-minitaj": dict(
        line="Mini Taj Cup 👑 gold + red crown trophy near Bhor, set of 4 (23\" to 30\").",
        body="Taj crown on top, rich red base. Looks royal on any prize stage.\n"
             "💬 DM or WhatsApp for price & bulk quotes. Save this for your next tournament 🔖",
        tags=["#crowntrophy", "#goldtrophy"]),
}

# Sun/Thu 14:30, Mon/Sat 19:00 IST
ORDER = [
    ("2026-12-05T19:00", "V-steel-mosaic"),
    ("2026-12-06T14:30", "A-cricket"),
    ("2026-12-07T19:00", "V-big3d"),
    ("2026-12-10T14:30", "C-crown"),
    ("2026-12-12T19:00", "H-tall"),
    ("2026-12-13T14:30", "B-league"),
    ("2026-12-14T19:00", "V-minitaj"),
    ("2026-12-17T14:30", "E-glitter"),
    ("2026-12-19T19:00", "D-royal"),
    ("2026-12-20T14:30", "G-silver"),
    ("2026-12-21T19:00", "F-gold"),
    ("2026-12-24T14:30", "I-modern"),
    ("2026-12-26T19:00", "J-mix"),
]


def hashtags(topical, i):
    tags = list(topical) + ["#trophyshop", "#pune", CLUSTERS[i % len(CLUSTERS)]["tag"]]
    assert len(tags) == 5 and len(set(tags)) == 5, tags
    return " ".join(tags)


def group_caption(g, i):
    n = len(g["names"])
    nums = ", ".join(str(k + 1) for k in range(n - 1)) + f" or {n}"
    items = "\n".join(f"{k + 1}️⃣ {name}" for k, name in enumerate(g["names"]))
    return (f"{g['line']}\n\n{items}\n\n"
            f"👇 Comment {nums}, and DM or WhatsApp us for the price.\n"
            "✅ Custom name plate & engraving  ✅ Bulk rates for tournaments\n\n"
            f"{seo(i)}\n{SEO_MR}\n\n{CONTACT}\n\n{hashtags(g['tags'], i)}")


def seo(i):
    return SEO_EN.format(**CLUSTERS[i % len(CLUSTERS)])


def video_caption(v, i):
    return (f"{v['line']}\n\n{v['body']}\n\n{seo(i)}\n{SEO_MR}\n\n{CONTACT}\n\n"
            f"{hashtags(v['tags'], i)}")


def main():
    for d in ("specs", "captions", "reels"):
        (Q / d).mkdir(exist_ok=True)
    qf = Q / "queue.json"
    old = {e["id"]: e for e in json.load(open(qf, encoding="utf-8"))} if qf.exists() else {}
    queue = []
    for i, (when, gid) in enumerate(ORDER):
        e = old.get(gid, {})
        if gid in GROUPS:
            g = GROUPS[gid]
            spec = dict(hook=g["hook"], kicker="NEW ARRIVALS  |  SM SPORTS & TROPHY HOUSE",
                        posters=[str(P / f) for f in g["files"]])
            for f in spec["posters"]:
                assert Path(f).exists(), f
            json.dump(spec, open(Q / "specs" / f"{gid}.json", "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
            cap = group_caption(g, i)
            sources = g["files"]
        else:
            cap = video_caption(VIDEOS[gid], i)
            sources = e.get("sources", [])
        media = Q / "reels" / f"{gid}.mp4"
        assert media.exists(), f"missing {media}"
        first = cap.splitlines()[0]
        assert len(first) <= 125, (gid, len(first), first)
        if e.get("status") != "posted":          # never rewrite what is already live
            (Q / "captions" / f"{gid}.txt").write_text(cap, encoding="utf-8")
        queue.append(dict(
            id=gid, when=e.get("when", when), media=f"reels/{gid}.mp4",
            caption_file=f"captions/{gid}.txt", sources=sources,
            location_id=e.get("location_id", LOCATION_BHOR),
            ai_label=e.get("ai_label", False),
            status=e.get("status", "pending"), attempts=e.get("attempts", 0),
            media_id=e.get("media_id"), permalink=e.get("permalink"),
            sha256=e.get("sha256"), posted_at=e.get("posted_at"),
            **({"original_when": e["original_when"]} if "original_when" in e else {})))
    # one promo story per reel, 90 min after it, with that reel's target areas on a pin badge
    import datetime as dt
    import subprocess
    import sys
    (Q / "stories").mkdir(exist_ok=True)
    for i, (_, gid) in enumerate(ORDER):
        reel = next(x for x in queue if x["id"] == gid)
        sid = f"S-{gid}"
        e = old.get(sid, {})
        c = HOME_CLUSTER if gid in POSTED_BEFORE_CLUSTERS else CLUSTERS[i % len(CLUSTERS)]
        sm = Q / "stories" / f"{sid}.mp4"
        if not sm.exists():
            subprocess.run([sys.executable, str(Q / "make_story.py"), str(Q / reel["media"]),
                            c["pin"], str(sm)], check=True)
        if gid in STORY_WHEN_OVERRIDE:
            swhen = STORY_WHEN_OVERRIDE[gid]
        else:
            swhen = (dt.datetime.fromisoformat(reel["when"]) + dt.timedelta(minutes=90)).strftime("%Y-%m-%dT%H:%M")
        queue.append(dict(
            id=sid, kind="story", after=gid, when=e.get("when", swhen),
            media=f"stories/{sid}.mp4", caption_file=None, sources=[reel["media"]],
            areas=c["pin"], location_id=e.get("location_id", LOCATION_BHOR),
            status=e.get("status", "pending"), attempts=e.get("attempts", 0),
            media_id=e.get("media_id"), permalink=e.get("permalink"),
            sha256=e.get("sha256"), posted_at=e.get("posted_at")))
    json.dump(queue, open(qf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(queue)} entries -> {qf}")


if __name__ == "__main__":
    main()
