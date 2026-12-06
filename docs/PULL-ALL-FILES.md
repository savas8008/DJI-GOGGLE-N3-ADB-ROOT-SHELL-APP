# Pulling the goggles' files to your PC, reliably

`app/tools/pull_all_files.py` copies every readable regular file under a
set of device directories to your local disk over ADB, with guards so it
can't hang forever or silently corrupt a transfer. It is **read-only**:
nothing is written to the device. See `docs/SAFETY.md` for the project's
overall write boundaries -- this tool doesn't touch any of them.

## Why not just `adb pull /`

- `/proc`, `/sys`, `/dev`, `/acct`, `/config` contain special files that
  can block forever on read or regenerate endlessly. This script always
  excludes them, even if you pass a root under one by mistake.
- A single giant `adb pull` has no per-file integrity check and one bad
  file can abort or silently corrupt the whole batch. This script pulls
  file-by-file, verifies each with SHA-256 (via the same root-shell
  `sha256sum` check `n3ctl.push_file` already uses in the other
  direction), and keeps going if one file times out or errors.
- It's resumable: re-running skips a local file whose size already
  matches the device's.

## Usage

```powershell
# After Connection -> Enable ADB in the app (or n3ctl.enable_adb()):
py -3.12 app\tools\pull_all_files.py

# Only specific directories:
py -3.12 app\tools\pull_all_files.py --roots /vendor/modem_firmware

# Skip anything bigger than 50 MB:
py -3.12 app\tools\pull_all_files.py --max-size-mb 50

# Faster, skip the sha256 check:
py -3.12 app\tools\pull_all_files.py --no-verify
```

Default roots: `/vendor`, `/system/etc`, `/data/dji`, `/data/local/tmp`,
`/sdcard`, `/blackbox`. Pass `--roots` to narrow or widen this list --
anything under `/proc`, `/sys`, `/dev`, `/acct`, `/config` is refused
regardless of what you pass.

## Output

```
app/state/pulls/<timestamp>/
  files/<device path, mirrored>
  manifest.json   -- machine-readable: which files, which status
  report.txt      -- human-readable summary
```

This directory is already covered by `.gitignore` (`app/state/*` is
ignored except `app/state/evidence/`), so a pull never ends up committed
by accident.

## Before sharing the output folder with anyone

A broad pull (the defaults, or anything under `/data/dji` or
`/blackbox`) includes this device's own logs, flight records and
pairing-related files. Check `report.txt` and the `files/blackbox`
subtree before sending the folder to anyone, including in a chat or an
issue report.

## What a "timeout" or "error" entry means

- **timeout**: the path looked like a regular file to `find`, but
  reading it over ADB didn't finish within its time budget. Usually a
  permission issue surfacing late, or a file that changed between
  listing and pulling. Not a sign of device damage -- it's just skipped.
- **error**: `adb pull` returned a non-zero exit code (commonly
  "Permission denied" from SELinux). The path and adb's own error text
  are in `report.txt`.
- **hash-mismatch**: the local copy's SHA-256 didn't match the device's
  `sha256sum` output. The script deletes the local copy in this case (so
  the size-only resume check can't skip it again); just re-run the tool
  and it will be pulled fresh.
