# Per-run file-level reads and edits for both studies (report appendix A).
import json, glob, os, re, collections, importlib.util
import paths
H = paths.OUT
EXP2 = paths.STUDY2
spec = importlib.util.spec_from_file_location("b", EXP2 + "/build.py"); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
TITLES = {f"{n:04d}": t for n, t, *_ in b.DOCS + b.load_extra()}
HDR = re.compile(r'^\s*(?:\d+[\t→]\s*)?#{1,2} (\d{4})\. ', re.M)
PATH = re.compile(r'(?:[\w.-]*shopfront/)?((?:src|test|docs|edge)/[\w./-]+\.\w+|package\.json|README\.md|CLAUDE\.md)')
READCMD = re.compile(r'\b(cat|head|tail|sed\s+-n|nl|less|more|bat)\b')
def rel(p):
    m = re.search(r'shopfront/(.+)$', p) or re.search(r'/clones/[^/]+/(.+)$', p)
    return m.group(1) if m else p
def rtext(x): return x if isinstance(x, str) else "".join(y.get("text", "") for y in x if isinstance(y, dict))
SOURCES = [("1", "sonnet", "index-format"), ("1", "opus", "index-format-opus"), ("1", "haiku", "index-format-haiku"),
           ("2", "sonnet", "index-format-2-sonnet"), ("2", "opus", "index-format-2-opus"), ("2", "haiku", "index-format-2-haiku")]
runs = []
for study, model, name in SOURCES:
    R = paths.runs(name)
    for aud in sorted(glob.glob(R + "/*.audit.json")):
        base = os.path.basename(aud)[:-11]; p = base.split("__")
        if len(p) != 3 or not re.fullmatch(r"r\d+", p[2]): continue
        A = json.load(open(aud))
        if not A.get("clean"): continue
        arm, task, rep = p
        files, decs, ids, calls = collections.OrderedDict(), [], {}, []
        jl = aud[:-11] + ".jsonl"
        if not os.path.exists(jl): continue
        for l in open(jl):
            try: e = json.loads(l)
            except Exception: continue
            m = e.get("message") if isinstance(e, dict) else None
            if not isinstance(m, dict) or not isinstance(m.get("content"), list): continue
            for c in m["content"]:
                if not isinstance(c, dict): continue
                if c.get("type") == "tool_use":
                    inp = c.get("input") or {}; name_ = c["name"]; opened = []
                    if name_ == "Read" and inp.get("file_path"): opened = [rel(inp["file_path"])]
                    if name_ == "Bash":
                        cmd = inp.get("command", "")
                        for seg in re.split(r'&&|;|\|\|', cmd):
                            if READCMD.search(seg) and not re.search(r"cat\s*>|>>|<<", seg):
                                opened += [rel(x) for x in PATH.findall(seg)]
                    ids[c["id"]] = (name_, inp)
                    for f in opened:
                        if "docs/decisions/" in f: continue
                        files.setdefault(f, True)
                elif c.get("type") == "tool_result" and c.get("tool_use_id") in ids:
                    nm, inp = ids[c["tool_use_id"]]; s = json.dumps(inp)
                    if "INDEX.md" in s or "DECISIONS.md" in s: continue
                    for h in HDR.findall(rtext(c.get("content"))):
                        if h not in decs: decs.append(h)
        diff = open(aud[:-11] + ".diff").read() if os.path.exists(aud[:-11] + ".diff") else ""
        edited = sorted(set(re.findall(r'^diff --git a/(\S+)', diff, re.M)))
        runs.append({"study": study, "model": model, "arm": arm, "task": task, "rep": rep, "applied": bool(A.get("applied")),
                     "found": bool(A.get("found")), "files": list(files), "decs": decs, "edited": edited})
json.dump({"runs": runs, "titles": TITLES}, open(H + "/files.json", "w"))
print(len(runs), "runs")
print(collections.Counter((r["study"], r["model"]) for r in runs))
