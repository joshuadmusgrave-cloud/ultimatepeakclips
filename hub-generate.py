#!/usr/bin/env python3
"""Generate hub-dashboard-draft.html from the current project state files.

READ-ONLY on state: reads ledger.csv, scoreboard.csv, log.md (tail),
media/edits/work/queue-state.txt, covers/, media/edits/mrbeast-*.mp4 and
media/edits/work/mrbeast-*-verify/VERDICT.md. Writes ONLY
hub-dashboard-draft.html next to this script. Never edits a state file.
Hyphens only in all output text.
"""
import csv
import html
import os
import re
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.abspath(__file__))
ET = ZoneInfo("America/New_York")
NOW = datetime.now(ET)
MRBEAST_END = datetime(2026, 11, 27, 22, 11, tzinfo=ET)


def esc(s):
    return html.escape(str(s) if s is not None else "")


def read_ledger():
    path = os.path.join(ROOT, "ledger.csv")
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append(row)
    return rows


def read_scoreboard():
    path = os.path.join(ROOT, "scoreboard.csv")
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append(row)
    return rows


def log_tail(n=220):
    path = os.path.join(ROOT, "log.md")
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    return lines[-n:], len(lines)


def mrbeast_state():
    """Scan finished MrBeast files and their verifier verdicts."""
    clips = []
    edits = os.path.join(ROOT, "media", "edits")
    work = os.path.join(ROOT, "media", "edits", "work")
    for name in sorted(os.listdir(edits)):
        if not (name.startswith("mrbeast-") and name.endswith(".mp4")):
            continue
        base = name[:-4]
        verdict = "unknown - no verifier dir found"
        vdir = os.path.join(work, base + "verify")
        vfile = os.path.join(vdir, "VERDICT.md")
        if os.path.isfile(vfile):
            with open(vfile, encoding="utf-8", errors="replace") as f:
                text = f.read()
            m = (re.search(r"Overall verdict:\s*(\w+)", text, re.I)
                 or re.search(r"## Overall:\s*(\w+)", text, re.I)
                 or re.search(r"# VERDICT:[^\n]*-\s*(PASS|FAIL)", text, re.I))
            verdict = m.group(1).upper() if m else "verdict file unreadable"
        size = os.path.getsize(os.path.join(edits, name))
        clips.append({"file": name, "size": size, "verdict": verdict})
    return clips


def main():
    ledger = read_ledger()
    board = read_scoreboard()
    tail, log_lines = log_tail()

    # Ledger analysis
    known_status = {"posted", "built", "scheduled", "banked", "processed",
                    "in-progress", "built-held", "verified"}
    corrupt = []
    for i, r in enumerate(ledger, start=2):
        if r.get("status") not in known_status or r.get(None):
            corrupt.append((i, r))
    status_c = Counter(r.get("status") for r in ledger)
    plat_c = Counter(r.get("platform") for r in ledger)
    with_id = [r for r in ledger if r.get("platform_id")]
    id_to_status = {}
    for r in with_id:
        id_to_status[r["platform_id"]] = r.get("status", "")
    blank_plat_with_id = [r for r in ledger if not r.get("platform") and r.get("platform_id")]
    ig_rows = [r for r in ledger if r.get("platform") == "Instagram"]
    tt_rows = [r for r in ledger if r.get("platform") == "TikTok"]
    yt_rows = [r for r in ledger if r.get("platform") in ("YouTube", "youtube")]

    # Scoreboard analysis
    board_plat = Counter(r.get("platform") for r in board)
    board_dates = sorted({r["date"] for r in board if r.get("date")})
    yt_board = [r for r in board if r.get("platform") == "YouTube"
                and r.get("date", "") >= "2026-11-27"]
    yt_board.sort(key=lambda r: (r["date"], r["time"]))
    tt_board = [r for r in board if r.get("platform") == "TikTok"
                and r.get("date", "") >= "2026-11-27"]
    ig_board = [r for r in board if r.get("platform") == "Instagram"
                and r.get("date", "") >= "2026-11-27"]

    # MrBeast
    clips = mrbeast_state()
    passed = [c for c in clips if c["verdict"] == "PASS"]
    failed = [c for c in clips if c["verdict"] == "FAIL"]
    pending = [c for c in clips if c["verdict"] not in ("PASS", "FAIL")]
    delta = MRBEAST_END - NOW
    if delta.total_seconds() > 0:
        h = int(delta.total_seconds() // 3600)
        m = int((delta.total_seconds() % 3600) // 60)
        countdown = f"{h} hours {m} minutes left until the 10:11 PM ET close"
    else:
        countdown = "WINDOW CLOSED - campaign ended 10:11 PM ET Nov 27"

    # queue-state freshness
    qs_path = os.path.join(ROOT, "media", "edits", "work", "queue-state.txt")
    qs_mtime = datetime.fromtimestamp(os.path.getmtime(qs_path), ET) if os.path.exists(qs_path) else None
    qs_lines = 0
    if os.path.exists(qs_path):
        with open(qs_path, encoding="utf-8", errors="replace") as f:
            qs_lines = sum(1 for _ in f)

    # covers
    covers_dir = os.path.join(ROOT, "covers")
    cover_files = sorted(os.listdir(covers_dir)) if os.path.isdir(covers_dir) else []
    sched_dir = os.path.join(covers_dir, "scheduled")
    sched_covers = sorted(os.listdir(sched_dir)) if os.path.isdir(sched_dir) else []
    # covers manifest: exists at media/edits/work/covers-manifest.csv but stale
    manifest_path = os.path.join(ROOT, "media", "edits", "work", "covers-manifest.csv")
    manifest_exists = os.path.exists(manifest_path)
    manifest_mtime = (datetime.fromtimestamp(os.path.getmtime(manifest_path), ET)
                      if manifest_exists else None)
    manifest_rows = 0
    if manifest_exists:
        with open(manifest_path, encoding="utf-8", errors="replace") as f:
            manifest_rows = sum(1 for _ in f) - 1

    owed_covers = [
        ("Vicki", "I0IOX8tXeW4", "Dec 1, 8:00 AM"),
        ("eggs2 - 3 Dark Secrets", "BuxyPyWUX1o", "Dec 2, 10:00 PM"),
        ("eggs3 - Aliens", "Kt-jZVBdPrM", "published Nov 26, 4:00 PM"),
        ("eggs4 - 4 Ocean Secrets", "Jq_Zb5MzKZ8", "Nov 26, 8:00 PM"),
        ("eggs5 - 4 Movie Secrets", "fkkiuJ2cOCY", "Nov 27, 6:00 AM"),
        ("eggs6 - 4 Strangest Encounters", "S_jHnIgu5ZI", "Nov 27, 10:00 AM"),
        ("eggs7 - 4 Hidden Finds", "garXNBJ2Yuo", "Nov 27, 2:00 PM"),
        ("Bigfoot", "vjlwFbc1y58", "Nov 27, 8:00 PM"),
        ("QR code", "BWtFDrSRz4Y", "Nov 28, 12:00 PM"),
        ("ps39", "TOYBUTJo9iw", "Nov 28, 4:00 PM"),
    ]

    tiktok_drafts = [
        ("T5G Real", "1604532357638"), ("T5G Sky and Sea", "1604532358918"),
        ("T5G Physics", "1602963821062"), ("T5G Car Systems", "unknown"),
        ("Key cloner", "unknown"), ("Satan", "1604864246022"),
        ("Hunger Games", "1604864264198"), ("Pennywise", "1600158178054"),
        ("funny3", "1602351169542"), ("funny4", "1604466126598"),
        ("jewelry", "1604466163718"), ("Chapter 1 pack", "1605081907206"),
        ("wanted", "1605081920006"), ("3 Guns", "1605631075590"),
        ("chapters", "1606211308038"), ("PC date", "1606211322630"),
        ("burned house", "1602381452038"), ("Horsemen", "1606211357958"),
        ("tut45", "unknown"), ("zx chaos", "unknown"), ("zx planes", "unknown"),
        ("tut85-89", "fresh uploads, not drafts"),
        ("Pilot 1 v2", "1607139600134"), ("Patch", "1606306764294"),
        ("eggs5", "1607644856070"), ("realism", "1608770347782"),
        ("sales", "1608976286726"), ("Your Free Jet Ski", "unknown"),
    ]

    def yt_rows_html():
        out = []
        for r in yt_board:
            pid = r["post_id"]
            st = id_to_status.get(pid, "unknown - not in ledger")
            link = f"https://youtube.com/shorts/{pid}" if pid else "unknown"
            out.append(
                f"<tr><td>{esc(r['date'])} {esc(r['time'])}</td>"
                f"<td>{esc(r['hook'])}</td><td>{esc(pid)}</td>"
                f"<td>{esc(st)}</td>"
                f"<td><a href=\"{esc(link)}\">{esc(link)}</a></td></tr>")
        return "\n".join(out)

    def tt_rows_html():
        out = []
        for r in tt_board:
            pid = r["post_id"]
            st = id_to_status.get(pid, "unknown - not in ledger")
            link = f"https://www.tiktok.com/@ultimatepeakclips/video/{pid}" if pid else "unknown"
            out.append(
                f"<tr><td>{esc(r['date'])} {esc(r['time'])}</td>"
                f"<td>{esc(r['hook'])}</td><td>{esc(pid)}</td>"
                f"<td>{esc(st)}</td>"
                f"<td><a href=\"{esc(link)}\">{esc(link)}</a></td></tr>")
        return "\n".join(out) or "<tr><td colspan=\"5\">No TikTok rows Nov 27 or later in scoreboard.csv.</td></tr>"

    def mrbeast_rows_html():
        titles = {
            "mrbeast-ps5-v1.mp4": "MrBeast Is Giving Away a Free PS5",
            "mrbeast-ps5-v2.mp4": "MrBeast Is Giving Away a Free PS5",
            "mrbeast-car-v1.mp4": "MrBeast Just Gave Away a Car",
            "mrbeast-jordans-v1.mp4": "MrBeast Is Giving Away $19,000 Jordans",
            "mrbeast-jordans-v2.mp4": "MrBeast Is Giving Away $19,000 Jordans",
            "mrbeast-switch-v1.mp4": "MrBeast Is Giving Away a Switch",
            "mrbeast-signed-v1.mp4": "MrBeast Signed These Items Live",
            "mrbeast-signed-v2.mp4": "MrBeast Signed These Items Live",
        }
        out = []
        for c in clips:
            ship = "DO NOT POST" if c["file"] in ("mrbeast-ps5-v1.mp4", "mrbeast-jordans-v1.mp4", "mrbeast-signed-v1.mp4") else (
                "READY TO POST" if c["verdict"] == "PASS" else "awaiting verifier")
            out.append(
                f"<tr><td>{esc(titles.get(c['file'], c['file']))}</td>"
                f"<td>{esc(c['file'])}</td>"
                f"<td>{c['size'] // 1000000}.{c['size'] % 1000000 // 100000} MB</td>"
                f"<td>{esc(c['verdict'])}</td><td>{esc(ship)}</td></tr>")
        return "\n".join(out)

    gen_time = NOW.strftime("%Y-%m-%d %I:%M %p ET")
    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>PeakClips Hub - Dashboard Draft (read-only)</title>
<style>
body {{ font-family: system-ui, sans-serif; max-width: 1100px; margin: 0 auto; padding: 16px; line-height: 1.45; }}
h1 {{ font-size: 1.5em; }} h2 {{ font-size: 1.2em; margin-top: 28px; border-bottom: 1px solid #ccc; padding-bottom: 4px; }}
table {{ border-collapse: collapse; width: 100%; font-size: 0.9em; }}
th, td {{ border: 1px solid #ccc; padding: 4px 8px; text-align: left; vertical-align: top; }}
th {{ background: #f0f0f0; }}
.warn {{ background: #fff3cd; border: 1px solid #e0a800; padding: 10px; }}
.bad {{ background: #fde8e8; border: 1px solid #c00; padding: 10px; }}
.good {{ background: #e6f4ea; border: 1px solid #2a7a2a; padding: 10px; }}
.muted {{ color: #555; }}
code {{ background: #f0f0f0; padding: 0 3px; }}
</style>
</head>
<body>
<h1>PeakClips Hub - Dashboard Draft (read-only)</h1>
<p class="muted">Generated {esc(gen_time)} from ledger.csv, scoreboard.csv, log.md (tail), queue-state.txt, covers/, and the MrBeast work files. Nothing here is live platform data. Anything the files do not establish is marked unknown. Hyphens only.</p>

<div class="warn"><strong>Data freshness warnings</strong>
<ul>
<li>queue-state.txt is STALE since Nov 22, 2026 ({qs_lines} lines, last modified {qs_mtime.strftime('%Y-%m-%d %I:%M %p ET') if qs_mtime else 'unknown'}). Never quote a backlog count from it.</li>
<li>scoreboard.csv has {len(board)} rows, dates {esc(board_dates[0]) if board_dates else 'unknown'} to {esc(board_dates[-1]) if board_dates else 'unknown'}. Many Nov 22-27 placements are NOT in it. Its schedule map ends Nov 30 (YouTube) and Nov 27 (TikTok / Instagram).</li>
<li>ledger.csv has {len(corrupt)} corrupted rows (see Data quality). {len(blank_plat_with_id)} rows carry a platform ID with a blank platform column.</li>
<li>covers-manifest.csv EXISTS at media/edits/work/covers-manifest.csv ({manifest_rows} rows) but is STALE since {manifest_mtime.strftime('%Y-%m-%d %I:%M %p ET') if manifest_mtime else 'unknown'} - it predates the 10 owed covers (Nov 26-28 videos). Covers owed are tracked from log.md, not from the manifest.</li>
<li>Instagram scheduled posts are invisible to us: no list, no link. IG rows below come only from ledger.csv / scoreboard.csv, which stop Nov 24 / Nov 27.</li>
<li>Slot maps lie. The YouTube grid below is file-derived only. Verify live in Studio before claiming a slot is open or filled.</li>
</ul></div>

<h2>At a glance (ledger.csv: {len(ledger)} rows)</h2>
<table>
<tr><th>Status</th><th>Count</th><th>Platform</th><th>Count</th></tr>
{''.join(f"<tr><td>{esc(k)}</td><td>{v}</td><td></td><td></td></tr>" for k, v in sorted(status_c.items(), key=lambda kv: -kv[1]))}
{''.join(f"<tr><td></td><td></td><td>{esc(k if k else '(blank)')}</td><td>{v}</td></tr>" for k, v in sorted(plat_c.items(), key=lambda kv: -kv[1]))}
</table>
<p>Rows with a platform ID: {len(with_id)}. Instagram rows: {len(ig_rows)} (all posted, latest date 2026-11-24). TikTok rows: {len(tt_rows)}. YouTube rows: {len(yt_rows)}.</p>

<h2>MrBeast x Whatnot - express lane (ends tonight 10:11 PM ET)</h2>
<p><strong>{esc(countdown)}</strong></p>
<p>Publish NOW, no scheduling. Platforms: TikTok, YouTube Shorts, Instagram Reels only. No Facebook. Submit each posted clip to Vyro, pin whatnot.com/invite/mrbeast, likes and comments ON. Josh wants to see each clip in chat when able.</p>
<table>
<tr><th>Title</th><th>File</th><th>Size</th><th>Verifier verdict</th><th>Ship state</th></tr>
{mrbeast_rows_html()}
</table>
<p>Pass: {len(passed)} - Fail: {len(failed)} - Pending: {len(pending)}. Posted so far: unknown - posting is the parent's step and no posted row exists yet in ledger.csv. Do NOT post mrbeast-ps5-v1.mp4, mrbeast-jordans-v1.mp4, or mrbeast-signed-v1.mp4 (all three FAILED verification, superseded by v2 builds).</p>

<h2>YouTube grid - 2-hour slots (scoreboard.csv, Nov 27-30)</h2>
<p class="muted">Scoreboard is the only file with times. Dec 1, Dec 3, and Dec 4 slots are NOT in scoreboard.csv - they live in log.md and Studio only, so they are not drawn here. Dec 2 log-confirmed slots: Prologue gAb2hZB8qTM Dec 2, 12:00 PM (scheduled, cover saved). Jugular expected Dec 2, 4:00 PM (NOT built yet - planned, not scheduled). Tribunal expected Dec 2, 8:00 PM (NOT built yet - planned, not scheduled). Metaphor Dec 2 slots (12 PM, 4 PM, 8 PM) were pulled Nov 27 and backfilled by Prologue, Jugular, tribunal in that order.</p>
<table>
<tr><th>Slot (ET)</th><th>Title</th><th>Video ID</th><th>Ledger status</th><th>Link</th></tr>
{yt_rows_html()}
</table>

<h2>TikTok - hourly (scoreboard.csv, Nov 27 and later)</h2>
<table>
<tr><th>Slot (ET)</th><th>Title</th><th>Post ID</th><th>Ledger status</th><th>Link</th></tr>
{tt_rows_html()}
</table>
<h3>TikTok drafts queue - 26 drafts, resume order from log.md</h3>
<p class="muted">Convert into the next open HOURLY slots in queue order. Pre-set draft times are superseded. Existing scheduled posts never move. Stop after three consecutive refusals. The cap toast is inconsistent - try scheduling, fall back to draft only if refused. Realism (1608770347782) and sales (1608976286726) both aimed at Dec 3, 4:00 AM but cuts holds that slot as a post - re-aim both at conversion. Metaphor Brief 2 and Brief 3 TikTok drafts were DELETED in the Nov 27 v1 pull - do not re-add them.</p>
<table>
<tr><th>#</th><th>Draft</th><th>Draft ID</th></tr>
{''.join(f"<tr><td>{i+1}</td><td>{esc(n)}</td><td>{esc(d)}</td></tr>" for i, (n, d) in enumerate(tiktok_drafts))}
</table>

<h2>Instagram - scheduled posts (ledger + scoreboard only)</h2>
<p class="muted">Ledger IG rows end Nov 24 (24 rows, all posted). Scoreboard IG rows end Nov 27 (24 rows). Scheduled IG posts for Dec 1-5 live in Business Suite only - no list, no link, no ID in any file. What is owed and known from log.md:</p>
<ul>
<li>Prologue Reel: NOT scheduled. Reels composer upload stalled at 0% for 8 minutes, no error (Nov 27, 2:47-2:56 PM). Target slot Sat Dec 5, 10:00 AM ET, still empty. Retry parked until after the MrBeast window.</li>
<li>Cheats Reel: scheduled Dec 5, 8:00 AM (post 2338184390086757).</li>
<li>Cuts Reel: scheduled Dec 5, 12:00 AM (post 2197382791663528).</li>
<li>Metaphor v1 IG posts were DELETED in the Nov 27 pull (1923014308689908, 2191833011543408, 2585467025212261). No Metaphor IG posts remain.</li>
<li>New rule (Nov 27, 2:58 PM): Instagram and Facebook are scheduled SEPARATELY. IG scheduled posts do NOT cross-post to Facebook.</li>
</ul>

<h2>Facebook - Ultimate Peak Clips Page (1498270560034712)</h2>
<div class="bad"><strong>BLOCKED - Page writes rate-limited since Nov 27, 2:30 PM.</strong> The block hits Josh too. Facebook scheduling is paused until it clears.</div>
<ul>
<li>Back catalog: 124 videos to schedule hourly as Reels, newest first, Nov 27 2:00 PM through Dec 2, 5:00 PM. 17 done, about 106 remain unscheduled. Resume in smaller batches once the limit clears, checking the Page first so nothing double-posts.</li>
<li>Held for later: eggs7, 3 Rules, Bigfoot - add once they air. Peanut pilot 2 excluded (Peanut cancelled Nov 24).</li>
<li>New videos: schedule to Facebook SEPARATELY from Instagram once the block clears. Caption = title + #GTA6 #GTA6Tips #GrandTheftAuto6.</li>
<li>Carve-out: MrBeast clips do NOT go to Facebook (campaign platforms only). Metaphor clips do NOT go to Facebook (campaign platforms only).</li>
<li>Never post PeakClips content to the Quill and Crown Page (1202422022959143) or Josh's personal profile.</li>
</ul>

<h2>Covers owed - 10 (PNGs rendered, in covers/)</h2>
<p class="muted">The Nov 26 catch-up job failed (Vicki upload failed twice, then a google.com/sorry reCAPTCHA). Re-test Vicki first in a fresh session, stop if it fails again. Covers have saved cleanly in fresh sessions since.</p>
<table>
<tr><th>Video</th><th>Video ID</th><th>Slot</th></tr>
{''.join(f"<tr><td>{esc(n)}</td><td>{esc(v)}</td><td>{esc(s)}</td></tr>" for n, v, s in owed_covers)}
</table>
<p>Covers on disk: {len(cover_files)} files in covers/, {len(sched_covers)} in covers/scheduled/. covers-manifest.csv: {'exists, ' + str(manifest_rows) + ' rows, last modified ' + (manifest_mtime.strftime('%Y-%m-%d %I:%M %p ET') if manifest_mtime else 'unknown') + ' - STALE, predates the 10 owed covers' if manifest_exists else 'MISSING'}.</p>

<h2>Verification queue</h2>
<ul>
<li>MrBeast: PS5 v2 verifier pending, car v1 verifier pending, Switch v1 verifier pending, signed v2 verifier pending (signed v1 FAILED, v2 built). Jordans v2 PASSED. Jordans v1, PS5 v1, and signed v1 FAILED (subtitle accuracy) - do not post.</li>
<li>Metaphor Heismay v3 (57.6s, built Nov 27): self-gate PASS, independent verifier NOT run yet - verifier was closed mid-run by the MrBeast pause. Must be re-spawned from scratch on resume.</li>
<li>Metaphor v3s need Josh's explicit approval before scheduling (approval gate). Auto-approval does NOT apply to them.</li>
</ul>

<h2>Parked work (resume after the MrBeast window closes)</h2>
<ul>
<li><strong>Metaphor v3s first:</strong> Heismay v3 verifier, then Awakening v3 (not started - ending must play through, sentence finishes; same title cards; subtitles), then Switch 2 v3 (not started - subtitles only, same cut as v2).</li>
<li><strong>Jugular second:</strong> "Find the Ocelot Jugular in GTA 6". Part-built: VO take 3 done, jugular-m.ass written, title card done, jugular_final.py and jugular_gate.py written. Still owed: boundary verification frames, jugular_build.py (not written), render, gates, neon cover, independent verifier, log entries, ledger row. Expected slot Dec 2, 4:00 PM (parent confirms live).</li>
<li><strong>Tribunal (re-angled Brief 1):</strong> "Rockstar Revealed GTA 6 Online in Court". Not built. Expected slot Dec 2, 8:00 PM. Hard caveat: NOT a launch spec - do not state 32 players as a confirmed fact.</li>
<li><strong>Boomstick thread 16 (meteorites):</strong> held until the money pack publishes Dec 2, 8:00 AM.</li>
</ul>

<h2>X - manual uploads (Josh)</h2>
<p>X is NOT in the automated pipeline. Josh uploads to X himself. No X data exists in any project file, so every X cell is unknown until he reports a post. The hub must carry an X column per video with three states only: not posted, posted (link, when Josh gives it), not for X. Nothing here may auto-mark X as done.</p>
<table>
<tr><th>Video</th><th>X state</th><th>X link</th></tr>
<tr><td>All videos</td><td>unknown</td><td>unknown</td></tr>
</table>

<h2>What is owed - single checklist</h2>
<ul>
<li>MrBeast: post each verified clip NOW (TikTok / YouTube Shorts / Instagram Reels), submit to Vyro, pin whatnot.com/invite/mrbeast, show each clip to Josh in chat. Deadline tonight 10:11 PM ET.</li>
<li>Prologue Instagram Reel (Dec 5, 10:00 AM) - retry Reels composer after the MrBeast window.</li>
<li>Prologue Facebook Reel - once the Page block clears.</li>
<li>10 covers (list above).</li>
<li>26 TikTok drafts to convert in queue order.</li>
<li>About 106 Facebook back-catalog Reels once the block clears.</li>
<li>Heismay v3 verifier + Josh approval; Awakening v3; Switch 2 v3.</li>
<li>Jugular build + verification; tribunal build + verification.</li>
<li>Duplicate title awaiting Josh: sales MGUKL2Jd5_A (Dec 1, 10:00 PM) vs DpGrAAC9t2k (Dec 3, 6:00 AM), both "GTA 6 Made $3.79 Billion in One Day". Retitle needs his word.</li>
<li>Ledger repair: 4 corrupted rows, 106 blank-platform rows, 3 rows with a video ID in the platform column, 8 lowercase "youtube" rows.</li>
<li>Scoreboard backfill: Nov 22-27 placements missing.</li>
</ul>

<h2>Data quality - ledger.csv defects (exact)</h2>
<table>
<tr><th>Ledger line</th><th>File</th><th>Defect</th></tr>
{''.join(f"<tr><td>{ln}</td><td>{esc(r.get('our_file', ''))}</td><td>{esc('extra columns: ' + str(r.get(None)) if r.get(None) else 'status holds title text: ' + repr(r.get('status')) + ' / date holds: ' + repr(r.get('date')))}</td></tr>" for ln, r in corrupt)}
</table>
<p>Blank platform with a platform ID: {len(blank_plat_with_id)} rows (YouTube IDs sitting in platform_id with no platform label, e.g. vP7WpthzwBo, DpGrAAC9t2k, wzDr4eg1WdY). Lowercase "youtube" platform rows: 8. These are why the hub must repair the ledger before trusting its counts.</p>

<p class="muted">End of draft. Sources: ledger.csv ({len(ledger)} rows), scoreboard.csv ({len(board)} rows), log.md ({log_lines} lines, tail read), queue-state.txt ({qs_lines} lines, stale Nov 22), covers/ ({len(cover_files)} files), media/edits/mrbeast-*.mp4 ({len(clips)} files). Generated by hub-generate.py - re-run it to refresh. This page is a draft, not the hub.</p>
</body>
</html>
"""
    out = os.path.join(ROOT, "hub-dashboard-draft.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html_doc)
    print("wrote", out)
    print("ledger rows:", len(ledger), "status:", dict(status_c))
    print("corrupt ledger rows:", len(corrupt), "blank-platform with id:", len(blank_plat_with_id))
    print("scoreboard rows:", len(board), "dates:", board_dates[0] if board_dates else None, "to", board_dates[-1] if board_dates else None)
    print("youtube board rows Nov27+:", len(yt_board), "tiktok:", len(tt_board), "ig:", len(ig_board))
    print("mrbeast clips:", [(c["file"], c["verdict"]) for c in clips])
    print("covers on disk:", len(cover_files), "scheduled covers:", len(sched_covers), "manifest exists:", manifest_exists)


if __name__ == "__main__":
    main()
