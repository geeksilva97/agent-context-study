# Study 2 reading patterns (report section 8.6) from analysis/out/runs.json (extract.py).
import json, os, re, glob, statistics as st, collections
import paths
H = paths.OUT
EXP = paths.STUDY2
rows = json.load(open(H + "/runs.json"))
M = ["haiku", "sonnet", "opus"]; ARMS = ["i0-none", "i1-titles", "i2-summaries", "i3-triggers"]
BLIND = {"t17", "t18", "t19", "t20"}
DECOY = {"t5":["0147","0045"],"t6":["0027","0089"],"t7":["0093","0100"],"t8":["0092","0084"],"t9":["0083","0072"],
         "t10":["0101","0063"],"t11":["0054","0098"],"t12":["0148","0046"],"t13":["0067","0116"],"t14":["0043","0046"],
         "t15":["0145"],"t16":["0105","0003"],"t17":["0057"],"t18":["0084","0046"],"t19":["0056"],"t20":["0087"]}
body = {}
for p in glob.glob(EXP + "/arms/x150-i0-none/docs/decisions/*.md"):
    body[os.path.basename(p)[:4]] = open(p).read()
pct = lambda k, n: round(100 * k / n) if n else 0
out = {}
# A. where
where = {}
for k in ["index", "rule", "otherdec", "names", "docs", "src", "testfile", "test"]:
    where[k] = [pct(sum(any(k in c for c in r["calls"]) for r in rs), len(rs))
                for m in M for a in ARMS for rs in [[r for r in rows if r["model"] == m and r["arm"] == a]]]
out["where"] = where
# B. when (no index, per model)
def when(rs):
    n = len(rs); rws = {}
    for k in ["rule", "otherdec", "list", "search", "src", "edit", "test"]:
        rws[k] = [pct(sum(1 for r in rs if len(r["calls"]) > i and k in r["calls"][i]), n) for i in range(12)]
    return {"n": n, "rows": rws, "alive": [pct(sum(1 for r in rs if len(r["calls"]) > i), n) for i in range(12)]}
out["when"] = {m: when([r for r in rows if r["model"] == m and r["arm"] == "i0-none"]) for m in M}
out["when_titles"] = {m: when([r for r in rows if r["model"] == m and r["arm"] == "i1-titles"]) for m in M}
# C. lexical trail: does the agent's own search hit the relevant record's text? (no index)
def hits(pat, text):
    try: return re.search(pat, text, re.I) is not None
    except re.error: return pat.lower() in text.lower()
lex = {}
for m in M:
    for grp, T in [("experimenter", [f"t{i}" for i in range(5, 17)]), ("blind", sorted(BLIND))]:
        rs = [r for r in rows if r["model"] == m and r["arm"] == "i0-none" and r["task"] in T]
        hit = sum(any(hits(p, body[r["rel"]]) for p in r["pats"]) for r in rs)
        app = sum(r["applied"] for r in rs)
        lex[f"{m}/{grp}"] = {"n": len(rs), "search_hits_record": hit, "applied": app}
out["lex"] = lex
pertick = {}
for t in [f"t{i}" for i in range(5, 21)]:
    rs = [r for r in rows if r["arm"] == "i0-none" and r["task"] == t]
    c = collections.Counter(p for r in rs for p in r["pats"])
    pertick[t] = {"top": [p for p, _ in c.most_common(3)], "hit": pct(sum(any(hits(p, body[r["rel"]]) for p in r["pats"]) for r in rs), len(rs)),
                  "applied": pct(sum(r["applied"] for r in rs), len(rs))}
out["pertick"] = pertick
# D. look-alike pull in index arms
pull = {}
for m in M:
    for a in ARMS:
        rs = [r for r in rows if r["model"] == m and r["arm"] == a]
        dec = sum(any(d in r["opened"] for d in DECOY[r["task"]]) for r in rs)
        decfirst = 0
        for r in rs:
            idx = [r["opened"].index(d) for d in DECOY[r["task"]] if d in r["opened"]]
            if idx and (r["rel"] not in r["opened"] or min(idx) < r["opened"].index(r["rel"])): decfirst += 1
        relo = sum(r["rel"] in r["opened"] for r in rs)
        pull[f"{m}/{a}"] = {"n": len(rs), "opened_lookalike": pct(dec, len(rs)), "lookalike_before_rule": pct(decfirst, len(rs)),
                            "opened_rule_record": pct(relo, len(rs)), "median_opened": st.median(len(r["opened"]) for r in rs)}
out["pull"] = pull
# E. timing
tim = {}
for m in M:
    rs = [r for r in rows if r["model"] == m]
    fe = [r["first_edit"] + 1 for r in rs if r["first_edit"] is not None]
    after = sum(1 for r in rs if r["found_at"] is not None and r["first_edit"] is not None and r["found_at"] > r["first_edit"])
    fa = [r["found_at"] + 1 for r in rs if r["found_at"] is not None]
    tim[m] = {"median_calls_before_first_edit": st.median(fe), "found_after_first_edit": after, "found_runs": len(fa),
              "median_found_call": st.median(fa), "ran_tests": pct(sum(any("test" in c for c in r["calls"]) for r in rs), len(rs))}
out["timing"] = tim
json.dump(out, open(H + "/patterns.json", "w"))
print(json.dumps({k: out[k] for k in ["lex", "pull", "timing"]}, indent=0))
for t, v in pertick.items(): print(t, v)
print("where", json.dumps(where))
