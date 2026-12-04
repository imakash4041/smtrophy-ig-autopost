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

1. **Reels only.** Posters are never posted as single images. They're grouped 3–4 per
   themed "collection reel" (≈11 s, numbered, music, end card asking "comment 1-4").
2. **4 posts a week max**: Sun 14:30, Mon 19:00, Thu 14:30, Sat 19:00 IST.
   Never 2 posts within 3 hours. Never Tue/Wed.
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
- **Share each new reel to your Story** the same evening (the API can't post Stories with stickers).
- **Pin** your best customer reel + a "how to order" reel to the top of the profile.
- **Trending audio** can't be added through the API (the reels carry their own royalty-free
  music). For a big launch where a trending sound matters, post that one manually from the app.

## Files

- `queue.json` — the schedule and status of every post (edit times here)
- `reels/` — the exact videos that will be posted
- `captions/` — the exact captions
- `autopost.log` — what happened, when
- create an empty file named `PAUSE` here to stop all posting instantly
- `python autopost.py status` — see what's posted / pending
