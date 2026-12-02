# Per-run reading patterns for index-format-2: tags every tool call, records
# the order records were opened, searches, first edit and when the rule came back.
import json, glob, os, re, sys, tomllib
import paths
EXP = paths.STUDY2
cfg = tomllib.load(open(EXP + "/experiment.toml", "rb"))
FT = {t["id"].split("-")[0]: t["found_text"][0] for t in cfg["task"]}
PROMPT = {t["id"].split("-")[0]: t["prompt"] for t in cfg["task"]}
REL = {"t5":"0010","t6":"0028","t7":"0007","t8":"0018","t9":"0024","t10":"0036","t11":"0026","t12":"0015",
       "t13":"0011","t14":"0016","t15":"0029","t16":"0002","t17":"0023","t18":"0017","t19":"0037","t20":"0035"}
HDR = re.compile(r'^\s*(?:\d+[\t→]\s*)?#{1,2} (\d{4})\. ', re.M)
DECPATH = re.compile(r'decisions/(\d{4})-')
def rtext(x): return x if isinstance(x, str) else "".join(y.get("text", "") for y in x if isinstance(y, dict))
def tags(name, inp):
    t = set(); s = json.dumps(inp)
    if name in ("Edit", "Write"): t.add("edit")
    if name == "Glob": t.add("list")
    if name == "Grep": t.add("search")
    if name == "Read":
        p = inp.get("file_path", "")
        if re.search(r'INDEX\.md', p): t.add("index")
        elif "/docs/" in p: pass
        elif "/src/" in p: t.add("src")
        elif "/test/" in p: t.add("testfile")
    if name == "Bash":
        c = inp.get("command", "")
        if re.search(r'(^|[;&|(]\s*)(find|ls|tree)\b', c): t.add("list")
        if re.search(r'\b(grep|rg)\b', c): t.add("search")
        if re.search(r'INDEX\.md', c): t.add("index")
        if re.search(r'\b(cat|sed -n|head|tail)\b[^|;&>]*\bsrc/', c): t.add("src")
        if re.search(r'\b(cat|sed -n|head|tail)\b[^|;&>]*\btest/', c): t.add("testfile")
        if re.search(r"cat\s*>|>>|sed -i|\btee\b|perl -pi", c): t.add("edit")
        if re.search(r'npm (run )?test|node --test', c): t.add("test")
    if "docs" in s: t.add("docs")
    return t
def pats(name, inp):
    out = []
    if name == "Grep": out.append(inp.get("pattern", ""))
    if name == "Bash":
        for m in re.finditer(r'\b(?:grep|rg)\s+(?:-[A-Za-z]+\s+|--[a-z-]+(?:=\S+)?\s+)*(?:"([^"]+)"|\'([^\']+)\'|(\S+))', inp.get("command", "")):
            out.append(next(g for g in m.groups() if g))
    return out
rows = []
for model in ["haiku", "sonnet", "opus"]:
    R = paths.runs(f"index-format-2-{model}")
    for f in sorted(glob.glob(R + "/*.jsonl")):
        b = os.path.basename(f)[:-6]; p = b.split("__")
        if len(p) != 3: continue
        aud = f[:-6] + ".audit.json"
        if not os.path.exists(aud): continue
        A = json.load(open(aud))
        if not A["clean"]: continue
        arm, task, rep = p; t = task.split("-")[0]; rel = REL[t]
        calls, ids, opened, found = [], {}, [], None
        for l in open(f):
            try: e = json.loads(l)
            except Exception: continue
            m = e.get("message") if isinstance(e, dict) else None
            if not isinstance(m, dict) or not isinstance(m.get("content"), list): continue
            for c in m["content"]:
                if not isinstance(c, dict): continue
                if c.get("type") == "tool_use":
                    inp = c.get("input") or {}
                    ids[c["id"]] = len(calls)
                    calls.append({"tool": c["name"], "tags": tags(c["name"], inp), "pat": pats(c["name"], inp)})
                elif c.get("type") == "tool_result" and c.get("tool_use_id") in ids:
                    k = ids[c["tool_use_id"]]; r = rtext(c.get("content")); ct = calls[k]["tags"]
                    if FT[t] in r:
                        ct.add("rule")
                        if found is None: found = k
                    hs = HDR.findall(r)
                    if "index" not in ct:
                        for h in hs:
                            if h not in opened: opened.append(h)
                        if set(hs) - {rel}: ct.add("otherdec")
                        if rel in hs: ct.add("rule")
                        if DECPATH.search(r) and not hs: ct.add("names")
        first_edit = next((i for i, c in enumerate(calls) if "edit" in c["tags"]), None)
        rows.append({"model": model, "arm": arm.replace("x150-", ""), "task": t, "rep": rep,
                     "applied": bool(A["applied"]), "found": bool(A["found"]),
                     "calls": [sorted(c["tags"]) for c in calls], "pats": [x for c in calls for x in c["pat"]],
                     "opened": opened, "found_at": found, "first_edit": first_edit, "rel": rel})
json.dump(rows, open(os.path.join(paths.OUT, "runs.json"), "w"))
print(len(rows), "runs")
