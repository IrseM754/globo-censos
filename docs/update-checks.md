# Checking the official sources for new versions

The map's data come from files downloaded from official statistical offices (see each
`data/raw/<country>/<source>/SOURCE.md`). Until the project has a remote repository with GitHub
Actions, new releases are detected locally with a weekly scheduled task that only **checks and
notifies**; refreshing the data stays a manual, reviewed step.

## Pieces

| file | role |
|---|---|
| `config/update_checks.yaml` | one entry per source, with cheap *probes* (PxWeb/Eurostat update dates, API versions, ETag/Last-Modified, link sets, hashes of small metadata files) |
| `data/update_state.json` | last recorded fingerprint of every probe (versioned) |
| `pipeline/check_updates.py` | runs the probes and compares them with the state; `--exit-code` returns 3 when a source changed |
| `scripts/check-updates.ps1` | wrapper for Windows: runs the check with `.venv`, keeps the report in `logs/check-updates/`, notifies the phone via `scripts/notify.ps1` (ntfy) |

## Running it by hand

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check-updates.ps1
```

Options: `-NoNotify` (print only), `-NotifyUnchanged` (also notify when nothing changed, useful
to confirm the scheduled task runs), `-Record` (store the new fingerprints), and optional
source_ids (`eire/cso_saps2022 uk/nisra_census2021`) to check only some sources.

Exit codes: `0` no new version, `3` at least one source changed, anything else = the check failed.
Notifications:

- **changed** (high priority): the list of sources with a new version and the log file.
- **error** (high priority): `check_updates.py` itself failed (e.g. missing `.venv`, bad source id).
- **probe errors only** (low priority): no new version, but some probes could not be read
  (site down, blocked); their previous fingerprint is kept and they never count as a change.
- nothing is sent when everything is unchanged, unless `-NotifyUnchanged` is given.

By default the script does **not** record new fingerprints, so a detected change keeps being
reported every week until it has been processed.

## Scheduling it weekly (not done automatically)

The task is not created by the project's scripts; create it yourself if you want it. Example:
every Monday at 09:00, as the current user, without elevation (run from the project folder, so
that `$PWD` is the absolute path of the repository):

```powershell
schtasks /Create /TN "globo-censos check-updates" /SC WEEKLY /D MON /ST 09:00 /TR "powershell -NoProfile -ExecutionPolicy Bypass -File \`"$PWD\scripts\check-updates.ps1\`" -NotifyUnchanged"
```

Run it once to test, and remove it if no longer wanted:

```powershell
schtasks /Run /TN "globo-censos check-updates"
```

```powershell
schtasks /Delete /TN "globo-censos check-updates" /F
```

The computer must be on (and the user logged in) at that time; add `/RL LIMITED` explicitly if
your Windows defaults differ. Drop `-NotifyUnchanged` once you trust the task.

## When a source changed

1. Open the log in `logs/check-updates/` to see which probe changed (old and new fingerprint).
2. Check the publisher's page: a genuinely new edition (new reference year or corrected figures)
   versus a cosmetic change (page redesign, new unrelated file).
3. For a real update: run the source's `pipeline/download_*.py`, then its `transform_*.py`, then
   `pipeline/validate.py` and the tests; update the `SOURCE.md` (download date, reference year).
   A new reference year or a boundary change may need a decision (QUESTIONS.md).
4. Record the new fingerprints so the change stops being reported:

```powershell
.venv\Scripts\python.exe pipeline\check_updates.py --record <source_id>
```

5. Commit the data, `SOURCE.md` and `data/update_state.json` together.

Sources whose portal cannot be probed automatically are marked `manual` in
`config/update_checks.yaml` with the reason; they are listed in every report and have to be
checked by hand from time to time.
