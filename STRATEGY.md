# @smsportstrophy — Instagram posting strategy

Built 2026-12-04 from the account's own history: 197 posts, Nov 2024 – Dec 2026.
"Engagement" = likes + 2 × comments. Reach and views were not available: the
current token has no insights permission.

## What the numbers say

| Finding | Evidence |
|---|---|
| **Reels win.** | Reels median 29 vs photo posts 10 (≈3×). All of the top 12 posts are reels. |
| **Real customers win biggest.** | Top 4 posts (350, 266, 218, 136) are all "happy customer" reels. |
| **Poster spam hurts.** | Oct 2026: 26 posts, many near-identical posters → median fell to 10.5; several posters got 3–5. |
| **Best times (IST).** | 14:00–15:59 (median 29–37), then 19:00–20:59 (24–27). Mornings 09–13h are weakest (5–12). |
| **Best days.** | Sun (27), Mon (24), Thu (22). Weakest: Tue, Wed (17). |
| **Hashtags.** | 6–15 tags did best (median 23); 0 tags did worst (14). Local town tags appear on most top posts. |

## Rules the autoposter follows

1. **Reels + photo posts.** Posters are grouped 3–4 per themed "collection reel" (≈11 s,
   numbered, music, end card asking "comment 1-4"). Since 5 Dec 2026 (owner's request) each of
   those 39 posters also goes out once as its own photo post (`kind: "image"`, `P-*` ids).
2. **Reels: 4 a week**, Sun 14:30, Mon 19:00, Thu 14:30, Sat 19:00 IST.
   **Photo posts: one a day** (6 Dec 2026 – 13 Jan 2027) in the slot that day's reel doesn't
   use (reel at 14:30 → photo at 19:00, otherwise 14:30). A poster posts after its own
   collection reel where possible, and collections alternate day to day.
   Never 2 feed posts (reel or photo) within 3 hours. Watch the Oct-2026 lesson: if photo posts
   keep landing under ~10 likes, cut them to 2–3 a week (re-run `make_image_posts.py` after
   editing it) rather than letting them drag the reels down.
3. **No duplicates.** A file is never posted twice (sha256 check), and a caption whose first
   line matches any of the last 50 live posts is skipped. The 18 posters already on the page
   were found by image matching and left out of the queue.
4. **Missed slot → next day, same time**, never at a random hour.
5. **Every caption is written for search (Instagram search + Google):**
   - **Line 1 = keyword + place + hook**, under 125 chars, e.g. "Cricket trophies in Pune 🏏 …".
     Instagram shows only this line before "… more", and Google uses it like a page description.
   - **One plain local SEO sentence** saying what we sell and which towns we serve
     (Bhor, Saswad, Shirwal, Khed Shivapur, Nasrapur, Velhe, Wai, Pune), plus the same in **Marathi**
     for people who search in Marathi.
   - Numbered products, **one ask** (comment a number + DM/WhatsApp for price), contact block.
   - **Exactly 5 hashtags.** Instagram moved to a 5-hashtag limit in Dec 2025 and ranks on caption
     keywords more than tags now. Pattern: 2 topical + `#trophyshop` + `#pune` + one rotating town
     (`#bhor #saswad #shirwal #khedshivapur #nasrapur #kapurhol #velhe`).
   - **Location tag: Bhor** (Facebook place 571001013008601) on every post.
6. **No invented prices or claims.** Prices stay in DMs, as captions.md says.

## Target areas (same as the Boost audience)

| Cluster | Areas | Pin codes |
|---|---|---|
| Pune South | Kondhwa, NIBM, Katraj, Ambegaon | 411048, 411046 |
| Pune West/East | Kothrud, Viman Nagar, Wadgaon Sheri | 411038, 411014 |
| Sinhagad belt | Khanapur, Donje, Osade, Velhe | 411025, 412212 |
| Home base | Kapurhol, Bhor, Nasrapur, Bhatghar | 412205, 412206 |
| Satara highway | Shirwal, Khandala, Wai, Satara, Lonand/Phaltan | 415523 + towns |

**Free (organic) posts can't be restricted to areas**; Instagram decides who sees them. What we do:
each caption names one cluster ("Orders from Kondhwa, NIBM, Katraj and Ambegaon…") and uses that
cluster's town hashtag, rotating, so every area is covered every ~2 weeks. Location tag stays
**Bhor** (where the shop really is). Tagging a place you're not at is misleading and risks reach.

**Paid Boost (reaches exactly these pin codes; you do it in the app, Claude can't pay):**
1. Wait 24 h after a reel posts. Boost only the one with the most likes + comments that week.
2. Boost → Goal **"More messages"** (WhatsApp/DM = orders) → Audience: your saved target-area
   audience, age 18–55 → **₹150–200/day for 3 days** to start.
3. One boost a week. Before tournament season (Jan–Apr) raise it; in slow months pause.
4. After each boost, note messages received ÷ money spent in `boost-log.md` and keep what works.

**Photo-post stories ARE automatic (since 5 Dec 2026):** 90 min after each photo post a story
(`S-P-*`, poster + "NEW POST ON OUR PAGE" + area pin badge + the reels' royalty-free music) goes out.

**Reel stories (posted by you, NOT automatic):** reel story entries have status `manual`. Ready-made story files are in `stories/S-<reel>.mp4`. After each
reel goes live, post its story from the app: 1 location sticker (Pune) pinched tiny + one small
line of typed hashtags `#kondhwa #katraj #nibm #kothrud #vimannagar #bhor #kapurhol #shirwal
#satara #wai`, then add it to the "Order" highlight.

**Content that wins locally:** a customer reel that says the town name ("Happy customer from
Shirwal 🔥"). Your top post of all time named the customer's village. Ask every buyer from a target
area for a 10-second video at pickup.

## One-time profile settings for local SEO (do these in the Instagram app)

- **Settings → Account privacy → "Allow public photos and videos to appear in search engine results": ON.**
  This is what lets Google show your reels for searches like "trophy shop Bhor".
- **Name field** (searchable, separate from @username): `SM Trophy House | Trophy Shop Pune`.
- **Bio first line:** `Trophies & cups for tournaments · Kapurhol, Bhor, Pune · Bulk orders`.
- **Contact options / address** on the professional profile: Kapurhol, Near Bhor Phata, Pune,
  with the "Directions" button on.

## What only you can do (this moves the numbers most)

- **Shoot 1–2 customer reels a week** (customer holding the trophy, 10–20 s, say the town name).
  These are your best performers by far. Put them in `Reel/` and they'll be queued like the rest.
- **Reply to every comment within the first hour** after a post goes live. Comments are the
  signal the end card is designed to create; answering them doubles it.
- **Pin** your best customer reel + a "how to order" reel to the top of the profile.
- **Trending audio** can't be added through the API (the reels carry their own royalty-free
  music). For a big launch where a trending sound matters, post that one manually from the app.

## Files

- `queue.json` — the schedule and status of every post (edit times here)
- `reels/` — the exact videos that will be posted
- `images/` — the exact photos that will be posted; public copies Instagram fetches live in the
  public repo `imakash4041/smtrophy-ig-media` (photos only, nothing else). Don't rename them.
- `make_image_posts.py` — rebuilds the photo-post captions, images and queue slots
- `captions/` — the exact captions
- `stories/` — the promo story for each reel
- `stories_preview.jpg` — all stories side by side
- `autopost.log` — what happened, when
- create an empty file named `PAUSE` here to stop all posting instantly
- `python autopost.py status` — see what's posted / pending
