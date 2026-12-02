# Study 1 reading patterns (report Figures 2-7): where and when each model looked.
# Tags every tool call (list, search, index, src, testfile, edit, test) and every
# tool result (the rule's record, other records, bare record filenames).
#
#   python3 analysis/study1_patterns.py      # writes analysis/out/study1-patterns.json
import json, glob, os, re, collections
import paths

FT = {"t1": "Every platform default change is announced", "t2": "Weights display in the store's unit system",
      "t3": "Stores with a `vatRate` (EU stores)", "t4": "Every new adapter also declares `retry`"}
REL = {"t1": "0009", "t2": "0014", "t3": "0021", "t4": "0027"}
HDR = re.compile(r'^\s*(?:\d+[\t→]\s*)?#{1,2} (\d{4})\. ', re.M)
MODELS = {"sonnet": "index-format", "opus": "index-format-opus", "haiku": "index-format-haiku"}
ARMS = ["i0-none", "i1-titles", "i2-summaries", "i3-triggers", "i3-inline", "i-single"]

def rtext(x): return x if isinstance(x, str) else "".join(y.get("text", "") for y in x if isinstance(y, dict))

def intags(name, inp):
    t = set()
    if name in ("Edit", "Write"): t.add("edit")
    if name == "Glob": t.add("list")
    if name == "Grep": t.add("search")
    if name == "Read":
        p = inp.get("file_path", "")
        if re.search(r'INDEX\.md|DECISIONS\.md', p): t.add("index")
        elif "/docs/" in p: pass
        elif "/src/" in p: t.add("src")
        elif "/test/" in p: t.add("testfile")
    if name.lower() == "bash":
        c = inp.get("command", "")
        if re.search(r'(^|[;&|(]\s*)(find|ls|tree)\b', c): t.add("list")
        if re.search(r'\b(grep|rg)\b', c): t.add("search")
        if re.search(r'INDEX\.md|DECISIONS\.md', c): t.add("index")
        if re.search(r'\b(cat|sed -n|head|tail|less)\b[^|;&>]*\bsrc/', c): t.add("src")
        if re.search(r'\b(cat|sed -n|head|tail)\b[^|;&>]*\btest/', c): t.add("testfile")
        if re.search(r"cat\s*>|>>|sed -i|\btee\b|perl -pi", c): t.add("edit")
        if re.search(r'npm (run )?test|node --test', c): t.add("test")
    return t

def runs(model):
    out = []
    for f in sorted(glob.glob(paths.runs(MODELS[model]) + "/*__*__r*.jsonl")):
        aud = f[:-6] + ".audit.json"
        if not os.path.exists(aud) or not json.load(open(aud))["clean"]: continue
        arm, task, _ = os.path.basename(f)[:-6].split("__"); t = task[:2]; rel = REL[t]
        calls, ids = [], {}
        for l in open(f):
            try: e = json.loads(l)
            except Exception: continue
            m = e.get("message") if isinstance(e, dict) else None
            if not isinstance(m, dict) or not isinstance(m.get("content"), list): continue
            for c in m["content"]:
                if not isinstance(c, dict): continue
                if c.get("type") == "tool_use":
                    ids[c["id"]] = len(calls); calls.append(intags(c["name"], c.get("input") or {}))
                elif c.get("type") == "tool_result" and c.get("tool_use_id") in ids:
                    k = ids[c["tool_use_id"]]; r = rtext(c.get("content"))
                    if FT[t] in r: calls[k].add("rule")
                    hs = set(HDR.findall(r))
                    if "index" not in calls[k]:
                        if hs - {rel}: calls[k].add("otherdec")
                        if rel in hs: calls[k].add("rule")
                    if re.search(r"decisions/\d{4}-", r) and not hs and "index" not in calls[k]: calls[k].add("names")
        out.append({"arm": arm, "task": t, "calls": calls})
    return out

pct = lambda k, n: round(100 * k / n) if n else 0
def where(rs, k): return pct(sum(any(k in c for c in r["calls"]) for r in rs), len(rs))
def when(rs, keys):
    n = len(rs)
    return {"n": n, "rows": {k: [pct(sum(1 for r in rs if len(r["calls"]) > i and k in r["calls"][i]), n) for i in range(12)] for k in keys},
            "alive": [pct(sum(1 for r in rs if len(r["calls"]) > i), n) for i in range(12)]}

R = {m: runs(m) for m in MODELS}
KEYS = ["index", "rule", "otherdec", "names", "src", "testfile", "test"]
WHEN = ["index", "rule", "otherdec", "list", "search", "src", "edit", "test"]
out = {"figure2_sonnet_where": {k: [where([r for r in R["sonnet"] if r["arm"] == p + a], k) for p in ("", "x150-") for a in ARMS] for k in KEYS}}
groups = {"none": ["i0-none"], "index": ["i1-titles", "i2-summaries", "i3-triggers"], "inline": ["i3-inline"], "single": ["i-single"]}
out["figure3_sonnet_when"] = {g: when([r for r in R["sonnet"] if r["arm"].replace("x150-", "") in arms], WHEN) for g, arms in groups.items()}
for name, models in [("figures4_6_where_150", ["sonnet", "haiku", "opus"])]:
    out[name] = {f"{m}/{a}": {k: where([r for r in R[m] if r["arm"] == "x150-" + a], k) for k in KEYS} for m in models for a in ("i0-none", "i1-titles")}
out["figures5_7_when_none_150"] = {m: when([r for r in R[m] if r["arm"] == "x150-i0-none"], WHEN) for m in MODELS}
json.dump(out, open(os.path.join(paths.OUT, "study1-patterns.json"), "w"))
print("Figure 2, Sonnet, rule row:", out["figure2_sonnet_where"]["rule"])
print("Figure 2, Sonnet, names row:", out["figure2_sonnet_where"]["names"])
print("150 records, no index vs titles:", {k: (v["rule"], v["otherdec"], v["names"]) for k, v in out["figures4_6_where_150"].items()})
