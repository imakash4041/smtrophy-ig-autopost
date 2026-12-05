# SM Sports & Trophy House — Instagram autopost

GitHub Actions posts the reels and photo posts in `queue.json` to @smsportstrophy at their scheduled
time (IST). Your PC can be off.

- **Schedule / status:** `queue.json` (`when` is IST, `status` is pending / posted / failed)
- **What will post:** `reels/` + `images/` + `captions/` (photos are fetched by Instagram from the public repo `imakash4041/smtrophy-ig-media`)
- **History:** `autopost.log`, `posts.log.md`
- **Strategy rules:** `STRATEGY.md`
- **Pause everything:** add an empty file named `PAUSE` to the repo (GitHub web: Add file → Create new file → name it `PAUSE` → Commit). Delete it to resume.
- **Credentials:** repository secrets `IG_USER_ID` and `IG_ACCESS_TOKEN` (Settings → Secrets and variables → Actions). Never commit them.
- Scheduled runs happen every 30 min between 13:30 and 21:00 IST. A slot outside that window
  will only post once the window opens.
