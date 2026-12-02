# Study 1 (report sections 4, 6, 7 and Table 11): rules applied per arm, size and
# model, with Wilson intervals, the Fisher's exact tests quoted in the report,
# and the ticket-level bootstrap.
#
#   python3 analysis/study1.py
import json, glob, os, itertools, collections
from math import comb, sqrt
import paths

MODELS = {"sonnet": "index-format", "opus": "index-format-opus", "haiku": "index-format-haiku"}
ARMS = ["i0-none", "i1-titles", "i2-summaries", "i3-triggers", "i3-inline", "i-single"]
TASKS = ["t1", "t2", "t3", "t4"]

def load(model):
    """{(arm, size, task): [applied, ...]} over clean runs. Pilot files without '__' are skipped."""
    cell = collections.defaultdict(list); found = collections.Counter(); rna = collections.Counter()
    for f in glob.glob(paths.runs(MODELS[model]) + "/*__*__r*.audit.json"):
        d = json.load(open(f))
        if not d["clean"]: continue
        size = 150 if d["arm"].startswith("x150-") else 40
        k = (d["arm"].replace("x150-", ""), size, d["task"].split("-")[0])
        cell[k].append(bool(d["applied"]))
        found[model] += bool(d["found"]); rna[model] += bool(d["found"]) and not d["applied"]
    return cell, found[model], rna[model]

def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h) * 100, min(1, c + h) * 100

def fisher(a, n1, c, n2):
    """Two-sided Fisher's exact test for a/n1 vs c/n2."""
    n = n1 + n2; c1 = a + c
    p = lambda x: comb(n1, x) * comb(n - n1, c1 - x) / comb(n, c1)
    p0 = p(a)
    return sum(p(x) for x in range(max(0, c1 - (n - n1)), min(n1, c1) + 1) if p(x) <= p0 * (1 + 1e-9))

C = {m: load(m) for m in MODELS}
def k_n(model, arms, size, tasks=TASKS):
    cell = C[model][0]
    v = [x for a in arms for s in ([size] if size else [40, 150]) for t in tasks for x in cell.get((a, s, t), [])]
    return sum(v), len(v)

for m in MODELS:
    cell, found, rna = C[m]
    print(f"\n### {m}: rules applied (Wilson 95% CI); found {found}, read-not-applied {rna}")
    for a in ARMS:
        parts = []
        for s in (40, 150):
            k, n = k_n(m, [a], s)
            if n: lo, hi = wilson(k, n); parts.append(f"{s}: {k}/{n} [{lo:.0f}-{hi:.0f}%] per ticket {[sum(cell[(a, s, t)]) for t in TASKS]}")
        if parts: print(f"  {a:13} " + " | ".join(parts))

ptr = ARMS[1:]
print("\n### Tests quoted in the report")
tests = [
    ("Sonnet none vs any pointer, 40", k_n("sonnet", ["i0-none"], 40), k_n("sonnet", ptr, 40)),
    ("Sonnet none vs any pointer, 150", k_n("sonnet", ["i0-none"], 150), k_n("sonnet", ptr, 150)),
    ("Sonnet none vs any pointer, pooled", k_n("sonnet", ["i0-none"], None), k_n("sonnet", ptr, None)),
    ("Sonnet titles 150 vs summaries 150", k_n("sonnet", ["i1-titles"], 150), k_n("sonnet", ["i2-summaries"], 150)),
    ("Sonnet none 40 vs 150", k_n("sonnet", ["i0-none"], 40), k_n("sonnet", ["i0-none"], 150)),
    ("Sonnet none, vendor 40 vs 150", k_n("sonnet", ["i0-none"], 40, ["t4"]), k_n("sonnet", ["i0-none"], 150, ["t4"])),
    ("Sonnet none, weight 40 vs 150", k_n("sonnet", ["i0-none"], 40, ["t2"]), k_n("sonnet", ["i0-none"], 150, ["t2"])),
    ("Opus none vs Sonnet none, 150", k_n("opus", ["i0-none"], 150), k_n("sonnet", ["i0-none"], 150)),
    ("Opus none vs Opus titles, 150", k_n("opus", ["i0-none"], 150), k_n("opus", ["i1-titles"], 150)),
    ("Opus vs Sonnet none, checkout, 150", k_n("opus", ["i0-none"], 150, ["t1"]), k_n("sonnet", ["i0-none"], 150, ["t1"])),
    ("Haiku none vs any pointer, 40", k_n("haiku", ["i0-none"], 40), k_n("haiku", ptr, 40)),
    ("Haiku none vs any pointer, 150", k_n("haiku", ["i0-none"], 150), k_n("haiku", ptr, 150)),
    ("Haiku titles 150 vs summaries 150", k_n("haiku", ["i1-titles"], 150), k_n("haiku", ["i2-summaries"], 150)),
    ("Haiku titles 150 vs other pointers 150", k_n("haiku", ["i1-titles"], 150), k_n("haiku", ptr[1:], 150)),
    ("Haiku titles 150 vs titles 40", k_n("haiku", ["i1-titles"], 150), k_n("haiku", ["i1-titles"], 40)),
    ("Haiku none vs Sonnet none, pooled", k_n("haiku", ["i0-none"], None), k_n("sonnet", ["i0-none"], None)),
    ("Haiku none vs Sonnet none, 150", k_n("haiku", ["i0-none"], 150), k_n("sonnet", ["i0-none"], 150)),
    ("Haiku none vs Opus none, 150", k_n("haiku", ["i0-none"], 150), k_n("opus", ["i0-none"], 150)),
]
for name, (a, n1), (c, n2) in tests:
    print(f"  {name:40} {a}/{n1} vs {c}/{n2}  p = {fisher(a, n1, c, n2):.2g}")

def per_ticket(model, arms, size):
    return [sum(C[model][0].get((a, s, t), []).count(True) for a in arms for s in ([size] if size else [40, 150])) for t in TASKS], \
           len([x for a in arms for s in ([size] if size else [40, 150]) for x in C[model][0].get((a, s, TASKS[0]), [])])

def boot(A, nA, B, nB):
    """Exact ticket-level bootstrap: all 4^4 resamples of the 4 tickets."""
    diffs = sorted(sum(B[i] for i in idx) / (4 * nB) - sum(A[i] for i in idx) / (4 * nA) for idx in itertools.product(range(4), repeat=4))
    L = len(diffs)
    return round(diffs[int(0.025 * L)] * 100), round(diffs[int(0.975 * L) - 1] * 100)

print("\n### Table 11: ticket-level bootstrap (gap in points, 95% interval)")
rows = [
    ("Sonnet: no pointer -> any pointer", ("sonnet", ["i0-none"], None), ("sonnet", ptr, None)),
    ("Haiku: no pointer -> any pointer", ("haiku", ["i0-none"], None), ("haiku", ptr, None)),
    ("Opus: no index -> titles, 150", ("opus", ["i0-none"], 150), ("opus", ["i1-titles"], 150)),
    ("Haiku: titles -> summaries, 150", ("haiku", ["i1-titles"], 150), ("haiku", ["i2-summaries"], 150)),
    ("No pointer: Sonnet -> Haiku", ("sonnet", ["i0-none"], None), ("haiku", ["i0-none"], None)),
    ("No pointer, 150: Sonnet -> Opus", ("sonnet", ["i0-none"], 150), ("opus", ["i0-none"], 150)),
]
for name, a, b in rows:
    (A, nA), (B, nB) = per_ticket(*a), per_ticket(*b)
    gap = round((sum(B) / (4 * nB) - sum(A) / (4 * nA)) * 100)
    lo, hi = boot(A, nA, B, nB)
    print(f"  {name:36} {gap:+d} pts  [{lo:+d}, {hi:+d}]")
