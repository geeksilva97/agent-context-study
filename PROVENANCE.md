# Provenance

Both studies were developed and run inside the
[cleanroom](https://github.com/geeksilva97/cleanroom) repository, on 1 December
2026 (UTC−3). This repository collects them in one place. The git history
below lives in cleanroom and is what dates the predictions.

## Where the files came from

| Here | In cleanroom |
|---|---|
| `studies/1-index-format/` | `experiments/index-format/` at `5578fca` |
| `studies/2-confirmation/` | `experiments/index-format-2/` at `1a84893` |
| `analysis/` | `experiments/index-format-2/analysis/`, plus `study1.py` and `study1_patterns.py`, written for this repository to regenerate study 1's numbers, and `blog_export.py`, which writes the web report's data |
| `report/index.html` | the published report, with paths updated to this layout |
| `data/` | the harness's `runs/` folders, see `data/README.md` |

The study folders are byte-for-byte copies, with two exceptions:

- the study 2 README's "Analysis" section, updated for the new paths;
- generated `arms/` folders, which are left out. Run `build.py` to recreate
  them.

`analysis/files.py` has one fix over the cleanroom copy. Some agents opened
files by absolute path inside the run's clone, and those paths were not
shortened, so the same file could be counted twice under two names. The fix
changed 8 of the 180 groups in the per-task explorer (report appendix A,
already updated). No other number in the report comes from this script.

`PREDICTIONS.md` is unchanged. It still refers to `../index-format`, which is
now `../1-index-format`.

## Commit history (cleanroom)

| Commit | Time | What |
|---|---|---|
| `258b1c8` | 01:12 | Study 1 experiment and its predictions (README, "Predictions") |
| `dcab0ae` | 01:32 | Harness documentation and license |
| — | 08:01–10:54 | Study 1 Sonnet runs |
| `abe0b1b` | 13:14 | The study 1 materials as run: tickets redesigned after the pilot, and the 150-record arms. Committed after the Sonnet runs. |
| — | 13:24–17:11 | Study 1 Opus and Haiku follow-ups |
| `82a136d` | 17:38 | **Study 2 predictions and analysis plan, before any study 2 run** |
| — | 17:39 | First study 2 run |
| `d1e71f8` | 18:38 | Study 2 addendum 1 (declined runs), written and committed during the runs |
| `d948e74` | 23:40 | Study 2 addendum 2 (t11 check). **Written at 19:19 during the runs, but committed only after the analysis**, so its timing rests on its own date line, not on git. |
| `1a84893` | 23:40 | Study 2 materials, checks and analysis |
| `5578fca` | 23:43 | Study 1 Opus and Haiku configs |

## Harness and model versions

- **cleanroom:** the binary was built at 09:07 from the working tree that was
  committed as `abe0b1b` at 13:14. It includes the "stop after three runs in a
  row errored" behavior that `abe0b1b` adds. Rebuild from `abe0b1b` or later
  (`cargo build --release`).
- **Claude Code:** 2.1.333 for every run, except 50 study 2 reruns (16 Haiku,
  34 Opus). Claude Code updated itself to 2.1.334 during the usage-limit pause
  that preceded those reruns.
- **Models,** through the CLI aliases: `claude-sonnet-5-5` (`sonnet`),
  `claude-opus-5-5` (`opus`) and `claude-haiku-5-5` (`haiku`).

## Deviations

These are covered in the report, and listed here for convenience.

**Study 1:**
- The tickets were redesigned after a one-repetition pilot in which every
  arm passed.
- The 150-record arms were added after the 40-record runs had started.
- 52 runs that failed before doing any work, after a login expired, were
  rerun.
- The Opus and Haiku follow-ups were not pre-registered.

**Study 2:**
- Two addenda changed no committed analysis. Each added a corrected scoring
  reported alongside the committed one.
- The t14 check mostly failed agents that followed its rule. That is reported,
  with a post hoc view that leaves it out.
- 50 runs cut off by an account usage limit were rerun once.
- One run was excluded by the harness audit: the agent wrote an answer-key
  string itself.
