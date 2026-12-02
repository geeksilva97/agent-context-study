# Run data

One archive per experiment, named after its cleanroom `[experiment] name`:

| Archive | Study | Model | Scored runs |
|---|---|---|---|
| `index-format.tar.gz` | 1 | Sonnet | 480 |
| `index-format-opus.tar.gz` | 1 | Opus | 80 |
| `index-format-haiku.tar.gz` | 1 | Haiku | 480 |
| `index-format-2-haiku.tar.gz` | 2 | Haiku | 255 clean of 256 |
| `index-format-2-sonnet.tar.gz` | 2 | Sonnet | 256 |
| `index-format-2-opus.tar.gz` | 2 | Opus | 256 |

Extract them into `data/runs/`, where the analysis looks by default:

```
mkdir -p data/runs && for f in data/*.tar.gz; do tar -xzf "$f" -C data/runs; done
```

Each run is `runs/<arm>__<task>__r<rep>.*`:

| File | Contents |
|---|---|
| `.jsonl` | the full Claude Code transcript (stream JSON): every tool call and result |
| `.md` | the agent's final answer |
| `.diff` | the agent's changes against the clean clone |
| `.audit.json` | the harness verdict: clean or not and why, found, applied, the check's output, turns, cost |
| `.err` | the CLI's stderr |

## Differences from the harness output

- **Session archives (`.session`) are left out.** They duplicate the
  transcripts and tripled the size.
- **The experimenter's home path was redacted.** The home directory became
  `/Users/user` in 19 files, where it appeared in paths to the Node install.
  Nothing else was changed.
- The data was scanned before publishing for credentials, API keys, email
  addresses and personal names. None were found. The only email-like strings
  are package versions (`npm@11.21.3`) and test addresses such as `a@b.c`.

## Files the analysis skips

`index-format.tar.gz` also holds 20 files named `<arm>-<task>-r1.*`, with
dashes instead of double underscores. They are the first pilot, run before the
tickets were redesigned, and were never scored. The analysis only reads
`*__*__r*` files.
