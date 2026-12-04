"""Build specs, captions and queue.json for the December 2026 batch."""
import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\akash\Desktop\smtrophyhouse-instagram-posts")
Q = ROOT / "_autopost"
P = ROOT / "Posts"

LOCAL = "#pune #bhor #saswad #khedshivapur #shirwal #nasrapur #kapurhol #punecricket"
CONTACT = ("📍 SM Sports And Trophy House, Kapurhol, Near Bhor Phata, Pune\n"
           "📞 +91 98213 63548 / +91 97684 62417")

GROUPS = {
    "A-cricket": dict(
        hook="4 CRICKET TROPHIES",
        files=["image-1788439826257.png", "WhatsApp Image 2026-12-04 at 8.07.54 PM (1).jpeg",
               "WhatsApp Image 2026-12-04 at 8.07.53 PM (2).jpeg", "1076-batsman-cup.png"],
        names=["Cricket Cup", "Cricket 1076", "Cricket 1077", "Batsman 1076"],
        line="Tournament aa raha hai? 🏏 4 new cricket trophies, pick your favourite 👇",
        tags="#crickettrophy #boxcricket #tournamenttrophy #trophy"),
    "B-league": dict(
        hook="LEAGUE TROPHIES",
        files=["1081-cricket-trophy.png", "ss-cup.png", "1052-sport-tower.png", "hunter-cup.png"],
        names=["Cricket Championship 1081 (set of 6)", "SS Cup", "Sport Tower", "Hunter Cup"],
        line="Box cricket, gully league, premier league — winner ki trophy ithe milel 🏆",
        tags="#boxcricket #premierleague #crickettrophy #trophy"),
    "C-crown": dict(
        hook="THE CROWN SERIES",
        files=["462-crown-globe-cup.png", "image-1788439793686.png",
               "1002-engraved-crown-cup.png", "image-1787827776463.png"],
        names=["Crown 462", "Crown 461 (set of 5)", "Engraved Crown Cup", "Eagle Crown Cup"],
        line="👑 Winner la crown dya. 4 crown-top trophies — which one is yours?",
        tags="#crowntrophy #goldcup #tournamenttrophy #trophy"),
    "D-royal": dict(
        hook="ROYAL COLLECTION",
        files=["crown-cup-tall.png", "774-crown-cup-logo.png", "ruby-crown-trophy.png",
               "image-1788426125790.png"],
        names=["Royal Crown Cup (up to 52\")", "Royal Crest (your logo on the base)",
               "Ruby Crown", "King Cup"],
        line="Stage var trophy disli pahije 👑 The Royal Collection — 4 statement pieces.",
        tags="#royaltrophy #annualfunction #corporateawards #trophy"),
    "E-glitter": dict(
        hook="4 GLITTER CUPS",
        files=["1062-sparkle-cup.png", "1103-glitter-cup.png", "1087-glitter-cup.png",
               "1117-glitter-cup.png"],
        names=["Sparkle Cup", "Glitter 1103", "Glitter 1087", "Glitter 1117"],
        line="✨ Light padla ki chamakte. 4 glitter cups for school & club events.",
        tags="#glittercup #schoolsports #sportsday #trophy"),
    "F-gold": dict(
        hook="GOLD CLASSICS",
        files=["1074.png", "Imperial cup.png", "spin-cup.png", "image-1788515934995.png"],
        names=["Regal 1074", "Imperial Cup", "Spin", "Amber Cup (set of 4)"],
        line="Classic gold, never out of style 🏆 4 all-rounder trophies for any event.",
        tags="#goldtrophy #goldcup #prizedistribution #trophy"),
    "G-silver": dict(
        hook="SILVER & STEEL",
        files=["oryx-cup.png", "WhatsApp Image 2026-12-04 at 8.07.54 PM.jpeg",
               "image-1788517575657.png", "image-1788436777461.png"],
        names=["Oryx Cup (up to 48\")", "Spiral Trophy (up to 3'4\")", "Marble Cup", "Spire Cup"],
        line="Gold sodun kahi vegla pahije? 4 silver & steel designs 🥈",
        tags="#silvertrophy #steeltrophy #uniquetrophy #trophy"),
    "H-tall": dict(
        hook="BIG TROPHIES",
        files=["image-1788423775101.png", "WhatsApp Image 2026-12-04 at 8.07.53 PM.jpeg",
               "WhatsApp Image 2026-12-04 at 8.08.01 PM.jpeg", "eiffel-tower-small-trophy.png"],
        names=["Jhaalar Cup (up to 62\")", "Kohinoor Cup (up to 2'6\")", "Omega Cup (up to 40\")",
               "Small Eiffel Tower"],
        line="Final match chi trophy mothi pahije 💪 4 big trophies, Jhaalar goes up to 62\"!",
        tags="#bigtrophy #finalmatch #tournamenttrophy #trophy"),
    "I-modern": dict(
        hook="MODERN DESIGNS",
        files=["BA Apex Cup .png", "Blade.png", "image-1788438469096.png", "image-1788783512500.png"],
        names=["Apex Cup (set of 4)", "Blade Cup", "AFC Cup", "Star Cage"],
        line="Sharp, modern, different ⚡ 4 new-age trophy designs.",
        tags="#moderntrophy #uniquetrophy #corporateawards #trophy"),
    "J-mix": dict(
        hook="3 NEW DESIGNS",
        files=["807-mozaic-cup.png", "901-champions-cup.png", "fairy-cup.png"],
        names=["Mozaic 807", "Champions 901 (set of 6)", "Fairy Cup"],
        line="3 new designs just landed in Kapurhol 🏆 Konti avadli? Comment kara 👇",
        tags="#newarrival #championscup #tournamenttrophy #trophy"),
}

VIDEOS = {
    "V-steel-mosaic": dict(
        file=ROOT / "Reel" / "SM_Steel_Cup_Set_of_4_Gold_Mosaic_Reel.mp4",
        caption=("Navin model aala! 🔥 Gold Mosaic Cup + full steel cup set of 4.\n\n"
                 "Shop madhe yeun bagha, kiva DM kara for price & bulk orders.\n\n"
                 f"{CONTACT}\n\n#steelcup #mosaiccup #crickettrophy #trophy {LOCAL}")),
    "V-big3d": dict(
        file=ROOT / "Reel" / "SM_Trophy_Big_3D_Cup_Reel_MASTER.mp4",
        caption=("Big 3D Cup 🏆 tiered crown lid, silver & gold body, set of 4.\n\n"
                 "Your Winner, Runner-up and Man of the Match — one design, one look.\n"
                 "💬 DM or WhatsApp for price & bulk quotes.\n\n"
                 f"{CONTACT}\n\n#big3dcup #steeltrophy #tournamenttrophy #trophy {LOCAL}")),
    "V-minitaj": dict(
        file=ROOT / "Reel" / "SM_Trophy_Mini_Taj_Cup_Reel_MASTER.mp4",
        caption=("Mini Taj Cup 👑 gold + red, taj crown on top, set of 4 (23\" to 30\").\n\n"
                 "Save this for your next tournament 🔖\n"
                 "💬 DM or WhatsApp for price & bulk quotes.\n\n"
                 f"{CONTACT}\n\n#minitajcup #goldtrophy #crowntrophy #trophy {LOCAL}")),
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


def group_caption(g):
    n = len(g["names"])
    nums = ", ".join(str(i + 1) for i in range(n - 1)) + f" or {n}"
    lines = "\n".join(f"{i + 1}️⃣ {name}" for i, name in enumerate(g["names"]))
    return (f"{g['line']}\n\n{lines}\n\n"
            f"Comment {nums} 👇 and DM us for the price.\n"
            "✅ Custom name plate & engraving  ✅ Bulk rates for tournaments\n\n"
            f"{CONTACT}\n\n{g['tags']} {LOCAL}")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    (Q / "specs").mkdir(exist_ok=True)
    (Q / "captions").mkdir(exist_ok=True)
    (Q / "reels").mkdir(exist_ok=True)
    old = {}
    qf = Q / "queue.json"
    if qf.exists():
        old = {e["id"]: e for e in json.load(open(qf, encoding="utf-8"))}
    queue = []
    for when, gid in ORDER:
        if gid in GROUPS:
            g = GROUPS[gid]
            n = len(g["files"])
            spec = dict(hook=g["hook"], kicker="NEW ARRIVALS  |  SM SPORTS & TROPHY HOUSE",
                        posters=[str(P / f) for f in g["files"]])
            for f in spec["posters"]:
                assert Path(f).exists(), f
            json.dump(spec, open(Q / "specs" / f"{gid}.json", "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
            media = Q / "reels" / f"{gid}.mp4"
            cap = group_caption(g)
            sources = g["files"]
        else:
            v = VIDEOS[gid]
            # Instagram-spec copy made with `post.py fixvideo` (originals exceed 25 Mbps)
            media = Q / "reels" / f"{gid}.mp4"
            assert media.exists(), f"run fixvideo for {gid} first"
            cap = v["caption"]
            sources = [str(Path(v["file"]).relative_to(ROOT))]
        (Q / "captions" / f"{gid}.txt").write_text(cap, encoding="utf-8")
        e = old.get(gid, {})
        queue.append(dict(
            id=gid, when=e.get("when", when), media=Path(media).relative_to(Q).as_posix(),
            caption_file=f"captions/{gid}.txt",
            sources=sources, ai_label=e.get("ai_label", False),
            status=e.get("status", "pending"), attempts=e.get("attempts", 0),
            media_id=e.get("media_id"), permalink=e.get("permalink"),
            sha256=e.get("sha256"), posted_at=e.get("posted_at")))
    json.dump(queue, open(qf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(queue)} entries -> {qf}")


if __name__ == "__main__":
    main()
