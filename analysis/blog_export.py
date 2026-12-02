# Data for the interactive web report: one replay file per study and model,
# with every clean run's tool calls in order (tool, short target, records seen,
# whether the rule came back). No tool output, no file contents.
#
#   python3 analysis/blog_export.py      # writes analysis/out/web/
import json, glob, os, re, shutil, tomllib
import paths

OUT = os.path.join(paths.OUT, "web"); os.makedirs(OUT, exist_ok=True)
HDR = re.compile(r'^\s*(?:\d+[\t→]\s*)?#{1,2} (\d{4})\. ', re.M)
DECPATH = re.compile(r'decisions/(\d{4})-')
ABS = re.compile(r'/(?:private/)?var/folders/[^\s"\']*?/(?:shopfront|clones/[^/\s"\']+)(?:/|(?=[\s"\']|$))')
ABS2 = re.compile(r'/(?:private/)?var/folders/[^\s"\']*')
HOME = re.compile(r'/Users/[^/\s"\']+')

REL1 = {"t1": "0009", "t2": "0014", "t3": "0021", "t4": "0027"}
REL2 = {"t5":"0010","t6":"0028","t7":"0007","t8":"0018","t9":"0024","t10":"0036","t11":"0026","t12":"0015",
        "t13":"0011","t14":"0016","t15":"0029","t16":"0002","t17":"0023","t18":"0017","t19":"0037","t20":"0035"}
SOURCES = [("1", "sonnet", "index-format", paths.STUDY1), ("1", "opus", "index-format-opus", paths.STUDY1),
           ("1", "haiku", "index-format-haiku", paths.STUDY1), ("2", "sonnet", "index-format-2-sonnet", paths.STUDY2),
           ("2", "opus", "index-format-2-opus", paths.STUDY2), ("2", "haiku", "index-format-2-haiku", paths.STUDY2)]

def clean(s):
    s = ABS.sub("", s); s = ABS2.sub("…", s); s = HOME.sub("~", s)
    s = " ".join(s.split())
    return s if len(s) <= 160 else s[:157] + "…"

def rtext(x): return x if isinstance(x, str) else "".join(y.get("text", "") for y in x if isinstance(y, dict))

def target(name, inp):
    if name in ("Read", "Edit", "Write", "NotebookEdit"): return clean(inp.get("file_path", ""))
    if name == "Grep":
        p = clean(inp.get("path", "")); return clean(inp.get("pattern", "")) + (f"  in {p}" if p else "")
    if name == "Glob": return clean(inp.get("pattern", ""))
    if name == "Bash": return clean(inp.get("command", "").split("\n")[0])
    if name == "LS": return clean(inp.get("path", ""))
    if name == "TodoWrite": return f"{len(inp.get('todos', []))} items"
    if name in ("Task", "Agent"): return clean(inp.get("description", ""))
    return ""

def kind(name, inp):
    s = json.dumps(inp)
    if name in ("Edit", "Write", "NotebookEdit"): return "edit"
    if name in ("Glob", "LS"): return "list"
    if name == "Grep": return "search"
    if name == "Read":
        p = inp.get("file_path", "")
        if re.search(r'INDEX\.md|DECISIONS\.md', p): return "index"
        if "/docs/" in p: return "doc"
        if "/test/" in p: return "test-file"
        return "code"
    if name == "Bash":
        c = inp.get("command", "")
        if re.search(r"cat\s*>|>>|sed -i|\btee\b|perl -pi", c): return "edit"
        if re.search(r'npm (run )?test|node --test', c): return "test"
        if re.search(r'INDEX\.md|DECISIONS\.md', c): return "index"
        if re.search(r'\b(cat|sed -n|head|tail|less|nl)\b[^|;&]*docs/', c): return "doc"
        if re.search(r'\b(grep|rg)\b', c): return "search"
        if re.search(r'(^|[;&|(]\s*)(find|ls|tree)\b', c): return "list"
        if re.search(r'\b(cat|sed -n|head|tail|less|nl)\b', c): return "code"
        return "shell"
    return "other"

meta = {"tasks": {}, "titles": {}}
for study, model, name, exp in SOURCES:
    cfg = tomllib.load(open(exp + ("/experiment.toml" if study == "2" else "/experiment.toml"), "rb"))
    for t in cfg["task"]:
        meta["tasks"][t["id"]] = {"study": study, "prompt": t["prompt"].strip(), "found_text": t["found_text"][0]}
FT = {k.split("-")[0]: v["found_text"] for k, v in meta["tasks"].items()}

for study, model, name, exp in SOURCES:
    REL = REL1 if study == "1" else REL2
    rows = []
    for aud in sorted(glob.glob(paths.runs(name) + "/*__*__r*.audit.json")):
        base = os.path.basename(aud)[:-11]; arm, task, rep = base.split("__")
        A = json.load(open(aud))
        if not A.get("clean"): continue
        t = task.split("-")[0]; rel = REL[t]
        steps, ids = [], {}
        for l in open(aud[:-11] + ".jsonl"):
            try: e = json.loads(l)
            except Exception: continue
            m = e.get("message") if isinstance(e, dict) else None
            if not isinstance(m, dict) or not isinstance(m.get("content"), list): continue
            for c in m["content"]:
                if not isinstance(c, dict): continue
                if c.get("type") == "tool_use":
                    inp = c.get("input") or {}
                    ids[c["id"]] = len(steps)
                    steps.append([c["name"], target(c["name"], inp), kind(c["name"], inp), [], 0])
                elif c.get("type") == "tool_result" and c.get("tool_use_id") in ids:
                    st = steps[ids[c["tool_use_id"]]]; r = rtext(c.get("content"))
                    hs = [] if st[2] == "index" else HDR.findall(r)
                    for h in hs:
                        if h not in st[3]: st[3].append(h)
                    if FT[t] in r or rel in hs: st[4] = 1
        rows.append({"arm": arm, "task": task, "rep": rep, "applied": bool(A.get("applied")), "found": bool(A.get("found")),
                     "cost": round(A.get("cost_usd") or 0, 4), "turns": A.get("num_turns"), "steps": steps})
    json.dump(rows, open(os.path.join(OUT, f"replay-s{study}-{model}.json"), "w"), separators=(",", ":"), ensure_ascii=False)
    print(study, model, len(rows), "runs")

files = json.load(open(os.path.join(paths.OUT, "files.json")))
meta["titles"] = files["titles"]
meta["rel"] = {**REL1, **REL2}
json.dump(meta, open(os.path.join(OUT, "meta.json"), "w"), ensure_ascii=False)
shutil.copy(os.path.join(paths.OUT, "explorer.json"), os.path.join(OUT, "explorer.json"))

# ---- summary.json: aggregates for the report's charts ----
GROUP = {"list": "explore", "search": "explore", "index": "docs", "doc": "docs", "code": "code", "test-file": "code",
         "edit": "edit", "test": "run", "shell": "run", "other": "run"}
over = {m: json.load(open(os.path.join(paths.OUT, f"overrides-{m}.json"))) for m in ("haiku", "sonnet", "opus")}
summ = {"counts": {}, "timing": {}, "kinds": {}, "foundApplied": {}}
for study, model, name, exp in SOURCES:
    R = json.load(open(os.path.join(OUT, f"replay-s{study}-{model}.json")))
    for r in R:
        t = r["task"].split("-")[0]
        k = f"{study}|{model}|{r['arm']}|{t}"
        c = summ["counts"].setdefault(k, [0, 0, 0, 0])
        corr = over[model].get(f"{r['arm']}__{r['task']}__{r['rep']}", r["applied"]) if study == "2" else r["applied"]
        c[0] += r["applied"]; c[1] += r["found"]; c[2] += 1; c[3] += bool(corr)
        fa = summ["foundApplied"].setdefault(f"{study}|{model}", [0, 0, 0, 0])
        fa[(0 if r["found"] else 2) + (0 if r["applied"] else 1)] += 1
        grp = "none" if r["arm"].endswith("i0-none") else "index"
        for g in ("all", grp):
            key = f"{study}|{model}|{g}"
            tm = summ["timing"].setdefault(key, {"runs": 0, "rule": [0] * 16, "edit": [0] * 16, "noRule": 0, "after": 0})
            kd = summ["kinds"].setdefault(key, {"runs": 0, "calls": {"explore": 0, "docs": 0, "code": 0, "edit": 0, "run": 0}})
            tm["runs"] += 1; kd["runs"] += 1
            rs = next((i for i, x in enumerate(r["steps"]) if x[4]), None)
            fe = next((i for i, x in enumerate(r["steps"]) if x[2] == "edit"), None)
            if rs is None: tm["noRule"] += 1
            else:
                tm["rule"][min(rs, 15)] += 1
                if fe is not None and rs > fe: tm["after"] += 1
            if fe is not None: tm["edit"][min(fe, 15)] += 1
            for x in r["steps"]: kd["calls"][GROUP.get(x[2], "run")] += 1
# Pre-registered study 2 tests, from analysis/analyze.py (bootstrap seed 1): [mean, lo, hi] in points.
summ["tests"] = {
    "haiku":  {"C1": [-1.6, -6.2, 3.1], "C3": [7.8, 0.0, 17.2], "C4t": [10.9, 1.6, 25.0], "C4s": [9.4, -3.1, 25.0], "C4g": [17.2, 4.7, 32.8]},
    "sonnet": {"C1": [-1.6, -4.7, 0.0], "C3": [6.2, 0.0, 17.2], "C4t": [37.5, 23.4, 53.1], "C4s": [35.9, 21.9, 53.1], "C4g": [42.2, 26.6, 59.4]},
    "opus":   {"C1": [-4.7, -14.1, 0.0], "C3": [0.0, 0.0, 0.0], "C4t": [6.2, 0.0, 17.2], "C4s": [1.6, -12.5, 15.6], "C4g": [1.6, -12.5, 15.6]},
}
summ["types"] = {}
cfg2 = tomllib.load(open(paths.STUDY2 + "/experiment.toml", "rb"))
json.dump(summ, open(os.path.join(OUT, "summary.json"), "w"), separators=(",", ":"))
print("summary", len(summ["counts"]), "cells")
