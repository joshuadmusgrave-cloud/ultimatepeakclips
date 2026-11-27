# Ultimate Peak Clips Hub

One page, every video, every platform, what is posted, what is scheduled, what is owed.

- `index.html` is the hub dashboard (generated snapshot, refreshed by re-running `hub-generate.py`).
- `hub-spec.md` is the design spec.
- `hub-generate.py` reads the local ledger, scoreboard, log, and covers files and regenerates the dashboard. It never edits state.

Deployed on Vercel, password-protected. Data lives in Supabase.
