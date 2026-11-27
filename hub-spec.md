# PeakClips Hub - Design Spec

Status: DESIGN ONLY. Do not build yet. The MrBeast express window owns the lane until tonight, Nov 27, 10:11 PM ET. Nothing in this spec touches the live lane, the schedulers, or any platform account.

## 1. Why a hub, in one paragraph

State lives in five places that disagree: log.md (1,542 lines, narrative), ledger.csv (372 rows, placements), scoreboard.csv (249 rows, views plus some schedule), queue-state.txt (115 lines, stale since Nov 22), and covers-manifest.csv (190 rows, stale since Nov 24). The three chats split creation (Empire), job reports (Ops), and trends/pivots (Analytics), and the four schedulers (YouTube Studio, TikTok Studio, Instagram/Business Suite, Facebook Page) each hold state the files cannot see. Josh's symptom is exact: videos are not lined up anymore. The hub fixes one thing: a single page that shows every video, where it sits on every platform, and what is owed on it, generated from the files that already exist, with anything unknown marked unknown instead of guessed.

## 2. What the hub shows

One row per video. Each row carries:

- Identity: our file name, posting title, source (source_id, source_title, source_channel), credit line, cover file.
- Build state: banked, built, verified (PASS/FAIL with verdict link), held, parked, or scheduled. Verdicts link to their VERDICT.md files.
- Per-platform state, one cell per platform: YouTube, TikTok, Instagram, Facebook, X. Each cell shows scheduled time (ET), platform ID, status (draft, scheduled, published, not posted), and a link. A cell with no data says unknown, never a guessed time.
- What is owed: cover not set, verification not run, draft not converted, Vyro not submitted, pin not done, X not posted. The owed list is the hub's most important feature. It is a checklist, not a report.
- Lane: GTA queue, Metaphor campaign, MrBeast express, parked. A video belongs to exactly one lane at a time.

The hub never shows a number it cannot trace to a file. Every count on the page names its source file and its date range.

## 3. Data model

### 3.1 The three source files stay the source of truth

The hub is generated, never hand-edited. It reads; it does not write state. The files keep their jobs:

- ledger.csv is the placement registry. One row per video per platform. It is the only file that says where a video is scheduled or posted.
- log.md is the narrative event record. Append-only. Every placement, move, pull, failure, and decision lands here with a real ET timestamp. (Known trap: some coordinator entries are labeled ET but are actually UTC. The hub trusts file mtimes and platform IDs over log timestamps when they conflict, and says so.)
- scoreboard.csv is the performance record. Views, likes, comments at 12h, 24h, 72h. It is NOT a schedule map. It holds some schedule times only because nothing else did, and that stops once the ledger carries times.

### 3.2 What must change in the files (repair before the hub trusts them)

The ledger as it stands on Nov 27 cannot be trusted blindly. Verified defects:

- 4 corrupted rows: ledger lines 286 (jewelry, title text spilled into the status column, date shifted), 306 (patch video, a YouTube ID sits in the platform column), 340 (pcports, title truncated into status, date holds the word "scheduled"), 354 (pcport, status holds " Sort Of", date shifted).
- 106 rows with a blank platform column, including 10 that carry a platform ID with no platform label (YouTube IDs such as vP7WpthzwBo, DpGrAAC9t2k, wzDr4eg1WdY).
- 3 rows with a video ID in the platform column (2YjHr139dQo, IVAhOKovyQ8, -Wl25RCRgtM).
- 8 rows with lowercase "youtube" as the platform.
- No time column anywhere in the ledger. Dates only. The YouTube 2-hour grid cannot be rebuilt from the ledger, which is why slot maps lie.
- No link column. No per-platform status column distinct from the video status.
- The ledger mixes two row kinds: source rows (one per build) and placement rows (one per platform post). The type column says "posted" on 243 rows and "source" on 122, but status and type do not line up cleanly.

Required schema change, applied once, before the hub goes live:

- ledger.csv gains three columns: scheduled_time (ET, full timestamp), link (full URL), placement_status (draft, scheduled, published).
- One row per video per platform. A video scheduled on three platforms gets three rows. Source rows keep type "source" and carry no platform fields.
- Repair the 4 corrupt rows, fill the 106 blank platforms (platform_id lookup against Studio/TikTok/IG records, log.md as fallback), normalize "youtube" to "YouTube", move video IDs out of the platform column.
- scoreboard.csv gets backfilled for the missing Nov 22-27 placements (about 30 rows by the Nov 27 count; the exact gap is whatever the ledger holds that the scoreboard does not).
- covers-manifest.csv gets regenerated from covers/ plus a ledger join. It is stale since Nov 24, 3:00 PM ET, and predates all 10 owed covers.
- queue-state.txt gets DELETED as a hand-maintained file. It is a second copy of the queue, stale since Nov 22, and it already caused a watchdog false alarm on Nov 27 (it ordered a rebuild of tut82-85 from stale text). The hub's queue view replaces it. Nothing else may hand-maintain a queue file.

### 3.3 Writers (who may change state, and when)

- Builders append a ledger source row at build time (status built) and a placement row at scheduling time (placement_status scheduled, with time, platform_id, and link).
- The parent appends or updates the placement row at posting time (placement_status published).
- Verifiers write VERDICT.md files only. They never edit the ledger.
- The hub generator reads ledger.csv, scoreboard.csv, log.md (tail), covers/, and the work dirs. It writes exactly one file: the hub HTML page. It never edits state.
- No worker writes to the hub page by hand. If the page is wrong, the fix goes into the source file, and the page is regenerated.

### 3.4 Derived views (computed, not stored)

- Queue: TikTok drafts, Facebook back catalog, covers owed, verification queue, parked work. Each is a query over the source files, computed at generation time.
- Grid: the lined-up schedule, computed from ledger placement rows (once times exist) plus scoreboard times as a stopgap until the ledger repair lands.
- X column: manual state only. Three values: not posted, posted (with link, when Josh gives it), not for X. Nothing in the pipeline may auto-mark X as done. No X data exists in any file today, so every X cell starts unknown.

## 4. Views

### 4.1 The lined-up grid (the view Josh asked for)

Four platform columns on one shared timeline:

- YouTube: 2-hour slots around the clock, no empty slots ever. Each slot shows the video, new/old alternation marker, and a live-verified badge when the slot was confirmed in Studio. Slots the files cannot establish are marked unknown, not filled by guesswork. Displaced videos show their tail destination in the same row.
- TikTok: hourly slots. Draft conversions land in the next open hourly slot in queue order. The cap toast is inconsistent, so the grid shows scheduled posts from Studio reads and drafts from the drafts queue separately, and never treats a toast as a hard gate.
- Instagram: scheduled posts from Business Suite. The grid shows what the files know (ledger IG rows end Nov 24, scoreboard IG rows end Nov 27) and marks everything after that unknown, because scheduled IG posts are invisible to us (no list, no link). The Prologue Reel retry and its Dec 5, 10:00 AM target slot appear as an owed item, not as a scheduled post.
- Facebook: hourly Reels. Back catalog and new videos in one column. A BLOCKED banner shows while Page writes are rate-limited. New videos are scheduled separately from Instagram (Nov 27 rule). Caption rule shown on the view: title + #GTA6 #GTA6Tips #GrandTheftAuto6.
- X: a manual column. Josh uploads there himself. The grid shows his reported posts only.

### 4.2 Queues

- TikTok drafts: 26 drafts in resume order, with draft IDs and re-aim flags (realism and sales both aimed at Dec 3, 4:00 AM, but cuts holds that slot as a post). Metaphor Brief 2 and 3 drafts are gone (deleted in the Nov 27 pull) and must not reappear.
- Facebook back catalog: 124 videos, 17 done, about 106 remain, newest first, hourly. Held items (eggs7, 3 Rules, Bigfoot) listed separately. Peanut pilot 2 excluded.
- Covers owed: 10, with video IDs and slots (Vicki I0IOX8tXeW4 first - the Nov 26 catch-up failed on Vicki twice plus a reCAPTCHA; re-test Vicki first in a fresh session).
- Verification queue: every clip awaiting a verifier, with verdict status. MrBeast v2 rebuilds and the Heismay v3 verifier (must be re-spawned from scratch) sit here.
- Parked: Metaphor v3s (Heismay v3 built, unverified; Awakening v3 and Switch 2 v3 not started), Jugular (part-built, no render), tribunal (not built), Boomstick thread 16 (held until the money pack publishes Dec 2, 8:00 AM).

### 4.3 Live lanes

- MrBeast express: countdown to the 10:11 PM ET close, per-clip state (built, verifier verdict, posted to TikTok/YouTube/Instagram, Vyro submitted, pin done), and the rate math ($2.00 per 1,000 views, $1,000 cap per post, 5,000 views before a post pays). Current state at design time: 8 files on disk, 1 PASS (Jordans v2), 3 FAIL (Jordans v1, PS5 v1, signed v1), 4 awaiting verdicts (car v1, Switch v1, PS5 v2, signed v2), 0 posted. The lane template (countdown + per-clip checklist) is reused for any future express lane.
- GTA queue: the normal scheduled flow, driven by the grid.

### 4.4 Video detail

One row per video expands to: all placements with links, cover file, verdict file, source, credit line, and its owed items. This is the view Josh opens when he asks "where is this video."

### 4.5 What is owed (single checklist)

One list, every owed item in the operation, each with its owner (parent, builder, verifier, Josh) and its deadline. This is the page Josh checks, not the grid. It includes the duplicate-title decision (sales MGUKL2Jd5_A vs DpGrAAC9t2k, both "GTA 6 Made $3.79 Billion in One Day" - retitle needs his word).

## 5. Build recommendation

### 5.1 Simplest thing that works: static page, regenerated from the files

Build option A (recommended): a generator script (hub-generate.py, already written as the draft generator) that reads ledger.csv, scoreboard.csv, log.md, covers/, and the work dirs, and writes one static HTML page. No server, no database, no new account, no new failure mode. The parent re-runs it after every build, schedule, or post batch. Cost is near zero. It works during the MrBeast window and after it. Its honest limit: no live platform data, so slots are file-derived until someone verifies them live, and the page says so on every view.

Build option B (not recommended now): a small app with its own JSON store plus browser snapshot jobs that read Studio, TikTok, and Business Suite live. It is the exact failure mode that caused this mess: a second copy of state that drifts from the files. It also adds a service to keep alive and a sync problem to debug at 2 AM. Defer it until option A proves insufficient, and only then as a read-only snapshot feed into the same generator, never as a second store.

Phase 2, only if Josh asks for live slots: the existing hourly analytics browser run writes a small JSON snapshot of the Studio grid (and the TikTok/IG lists where readable). The generator merges it in, and every cell says whether it is live-verified or file-derived. Nothing else changes.

### 5.2 What to build first after the MrBeast window closes tonight

In order, no parallel work (the lane is serial):

1. Ledger repair and schema change. Fix the 4 corrupt rows, fill the 106 blank platforms, normalize the platform names, add scheduled_time, link, and placement_status columns, one row per video per platform. This is the foundation; the hub cannot trust its own counts until it lands.
2. Scoreboard backfill for Nov 22-27, and regenerate covers-manifest.csv from covers/ plus a ledger join.
3. Delete queue-state.txt. Replace it with the generated queue view. Tell the watchdog and director crons to read the hub instead of the file.
4. Run hub-generate.py and review the first full hub with Josh. Fix whatever he flags in the source files, not in the page.
5. Add the X column and let Josh mark his manual posts. Three states only: not posted, posted (with link), not for X.
6. Only then consider the live snapshot job (phase 2). Do not build it preemptively.

### 5.3 Rules for the build

- Do not build during the MrBeast window. The lane owns the machine and Josh's attention tonight.
- The hub is read-only display. It never posts, schedules, edits, or deletes anything on any platform.
- Hyphens only in all hub output, same as every other output.
- The hub must show its own freshness: generation time, source files and their dates, and what is unknown. A hub that hides its gaps is worse than no hub.
- Keep the generator small and re-runnable. If it grows past one script, it has become option B, and that needs Josh's word.

## 6. Current state snapshot (as the draft was generated, Nov 27, 3:50 PM ET)

- Ledger: 372 rows. posted 243, built 40, scheduled 31, banked 25, processed 21, in-progress 5, built-held 2, verified 1, published 1, plus 4 corrupt rows.
- Scoreboard: 249 rows, Nov 17-30. YouTube schedule map ends Nov 30. TikTok and Instagram maps end Nov 27.
- MrBeast: 8 files, 1 PASS, 3 FAIL, 4 pending, 0 posted. Window closes tonight 10:11 PM ET.
- TikTok drafts: 26. Facebook back catalog: about 106 of 124 remain, Page writes BLOCKED. Covers owed: 10. Prologue IG: not scheduled (Reels composer stalled). Metaphor v3s and Jugular parked. Tribunal not built. X: no data, manual only.

## 7. Files

- Spec: ~/workspace/gta6-clipping-page/hub-spec.md (this file)
- Draft dashboard: ~/workspace/gta6-clipping-page/hub-dashboard-draft.html
- Generator: ~/workspace/gta6-clipping-page/hub-generate.py (re-run to refresh the draft)
