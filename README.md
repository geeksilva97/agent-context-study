# Agent context study

Coding agents read the repository they work in. Teams try to steer them with
written context: `CLAUDE.md`, architecture decision records (ADRs), and indexes
of those documents. Two common claims are that the format of that context does
not matter, and that the agent "does not know what to look for", so documents
it is not pointed to go unread.

This repository holds two controlled experiments that test both claims with
Claude Code. It includes everything needed to check or rerun them: materials,
pre-registered predictions, run data and analysis.

**Report:** [`report/index.html`](report/index.html). Open it in a browser. It
has the full method, results, figures and a per-task explorer of what the agent
read.

## What was tested

A fictional multi-tenant storefront (plain Node). Each ticket is a short
product request whose correct implementation depends on a rule that only one
decision record states, and the easy implementation breaks that rule while the
test suite still passes. Arms differ only in how `CLAUDE.md` points to the
records:

- **No index:** the records exist, but `CLAUDE.md` does not mention them.
- **Titles, summaries or triggers:** `CLAUDE.md` says to read `docs/INDEX.md`,
  which lists each record by title, by a one-line summary, or by when to read it.
- **Inline triggers and single file** (study 1 only).

Every run ran in a fresh clone, sandboxed, with a clean agent config: no
memory, hooks, skills or earlier transcripts. A behavioral check decided
whether the rule was applied, with no LLM judge.

| | Study 1 | Study 2 |
|---|---|---|
| Question | Does a pointer help? Does the format matter? | Is the titles weakness seen in study 1 real? |
| Tickets | 4 | 16 new tickets, 4 written by an agent blind to the hypothesis |
| Records | 40 and 150 | 150 |
| Models | Sonnet (480 runs), Opus (80), Haiku (480) | Haiku (confirmatory), Sonnet, Opus: 256 runs each |
| Pre-registered | Predictions written before the runs | Predictions and analysis plan committed before the runs |

## Findings

1. **A pointer to the records helps, by an amount that depends on the model.**
   - Sonnet applied the rule in 25% of runs without one and 99.8% with one.
   - Haiku landed in between.
   - Opus found most records on its own (90%) and gained little.
2. **Index format barely matters.** Titles, summaries and triggers performed
   alike. Study 1 hinted that titles fail at 150 records. The pre-registered
   study 2 did not confirm it: for Haiku, summaries minus titles was −1.6
   points, with a 95% interval of −6 to +3.
3. **What decides look-alike cases is whether the index line describes the
   rule.** A record whose index line was silent about the rule lost to a
   better-sounding record in any format.
4. **When the agent reads the rule, it follows it.** In study 1, 936 of 937
   runs that read the rule applied it. The failure is discovery, not
   compliance.
5. **Discovery is lexical and early, and differs by model.**
   - Sonnet searches with the ticket's own words.
   - Opus searches by concept.
   - Haiku browses filenames.
   - Rules are found within the first 2–3 tool calls and almost never after
     the first edit.
6. **Who writes the test tickets matters.** Without an index, the
   experimenter's tickets were solved 87% of the time and the blind-written
   ones 50%.

The report's *Threats to validity* section lists the limits, including three
checks in study 2 that penalized correct behavior. Each was handled by a dated
addendum or reported separately.

## Layout

```
report/index.html        the full report
studies/1-index-format/  study 1: app, records, configs, checks, self-test
studies/2-confirmation/  study 2: same, plus PREDICTIONS.md and TICKETS.md
analysis/                every number in the report, from the run data
data/                    compressed run data for all 1,807 scored runs
PROVENANCE.md            where each file came from, commit history, deviations
```

## Reproduce the analysis (no API calls)

Requires Python 3.11+ and Node 22+.

```
mkdir -p data/runs && for f in data/*.tar.gz; do tar -xzf "$f" -C data/runs; done
python3 -I studies/1-index-format/build.py       # build the arms (needed by some scripts)
python3 -I studies/2-confirmation/build.py

python3 analysis/study1.py                        # study 1 tables and tests
python3 analysis/study1_patterns.py               # study 1 reading patterns
python3 analysis/analyze.py haiku sonnet opus     # study 2 pre-registered tests
for m in haiku sonnet opus; do python3 analysis/rescore.py $m; done
python3 analysis/analyze.py --corrected haiku sonnet opus
python3 analysis/extract.py && python3 analysis/patterns_agg.py   # study 2 reading patterns
python3 analysis/files.py && python3 analysis/files_agg.py        # per-task explorer data
python3 analysis/blog_export.py                                   # data for the interactive web report
```

Outputs go to `analysis/out/`. `blog_export.py` writes the interactive web
report's data to `analysis/out/web/`: aggregates, plus each run's tool calls in
order (tool name, path or search, records seen), without any tool output.

## Rerun the experiments

The runs use [cleanroom](https://github.com/geeksilva97/cleanroom), a macOS
harness that runs each agent session in a fresh clone under a Seatbelt sandbox
with a clean config, and audits every transcript. See `PROVENANCE.md` for the
exact version.

```
python3 -I studies/1-index-format/checks/selftest.py   # prove the checks (21 cases)
python3 -I studies/2-confirmation/checks/selftest.py   # (61 cases)
export CLAUDE_CODE_OAUTH_TOKEN=...                     # from `claude setup-token`
cd studies/2-confirmation && cleanroom run              # 256 Haiku runs, about $2.50
```

Costs from these runs: study 1 $40.87 in total, study 2 $75.49 in total (Opus
$53.77 of that).

## License

MIT. See [LICENSE](LICENSE).
