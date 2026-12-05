# Capturing raw device evidence into the repo

The project's probe scripts write read-only diagnostic captures to
`app/state/evidence/<timestamp>/`. That folder used to be fully gitignored,
so every capture stayed local and was lost between machines/sessions — this
note is how to pull a fresh one and get it committed.

## What changed

`.gitignore` excluded all of `app/state/` (runtime prefs, screenshot cache —
none of that is meant to be committed). It now excludes everything *except*
`app/state/evidence/`, so a capture folder created there is tracked like any
other file; the rest of `app/state/` stays ignored.

## Capturing

Every probe is read-only — `cat`, `ls`, `find`, `grep`, `getprop`, `dmesg`,
`logcat` — nothing writes to `/system`, `/vendor`, partitions, OTP, or any
goggles state. Each one opens a root shell via `n3ctl`, runs its commands,
writes one `.txt` file per command, and releases root when done.

Run from the repo root, goggles connected, in this order (each script finds
the *latest* timestamped folder and appends to it, so `probe_n3_radio.py`
must go first — it creates the folder):

```powershell
py -3.12 app/tools/probe_n3_radio.py             # creates the folder; ~28 broad captures + INDEX.md
py -3.12 app/tools/probe_n3_dump.py              # + dji_sdrs_agent / dji_engpc / dji_amt strings, logcat/config greps
py -3.12 app/tools/probe_n3_commands.py          # + commands.json (raw + keyword-filtered), related command files
py -3.12 app/tools/probe_n3_factory_scripts.py   # + locates test_sparrow2_*.sh / test_rf.sh / sdrlog scripts on-device
py -3.12 app/tools/probe_n3_factory_scripts2.py  # + full contents of each factory test script + lib_test_cases.sh
```

`app/tools/` has other portable probes that follow the same pattern and
append to the same folder if you want more
(`probe_n3_sdr_console*.py`, `probe_n3_amt_proto.py`, `probe_n3_uart_console.py`,
`probe_n3_sparrow_diag.py`, `probe_n3_engpc*.py`, `probe_n3_ipc.py`,
`probe_n3_wifi.py`, `probe_n3_video.py`, …).

## Committing

Once the folder exists under `app/state/evidence/`, it shows up as an
ordinary untracked folder in GitHub Desktop / `git status` — stage, commit,
and push it like any other change. Nothing else under `app/state/` is
affected.

## Why this matters here

This answers "did they leave a password in a file" / "how was the update
package extracted" type questions the honest way: by reading what is
*already unencrypted and reachable on the device*, not by breaking DJI's
signing or encryption. See `docs/ROOT-EXPLOIT.md` for the one vulnerability
class (unsanitized command injection) this project's root access actually
relies on, and `docs/SPARROW2-EVIDENCE.md` / `docs/RADIO-PROBE.md` for what
the original capture already ruled out for the radio chip specifically.
