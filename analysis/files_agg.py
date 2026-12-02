# Groups files.py output by study, model, task and arms (report appendix A).
import json, os, statistics as st, collections
import paths
H = paths.OUT
D = json.load(open(H + "/files.json")); runs, TITLES = D["runs"], D["titles"]
AREAS = [("dec", "Decision records"), ("styles", "Styles & theme"), ("pages", "Pages & components"), ("api", "API & data"),
         ("integ", "Integrations & jobs"), ("lib", "Lib, i18n, flags, server"), ("tests", "Tests"), ("config", "Config & docs")]
def area(f):
    if f.startswith(("src/styles", "src/theme")): return "styles"
    if f.startswith(("src/pages", "src/components")): return "pages"
    if f.startswith(("src/api", "src/legacy", "src/tenants", "src/orders", "src/inventory")): return "api"
    if f.startswith(("src/integrations", "src/jobs", "src/warehouse", "src/analytics")): return "integ"
    if f.startswith(("src/lib", "src/i18n", "src/flags", "src/server")): return "lib"
    if f.startswith("test/"): return "tests"
    if f.startswith("src/"): return "lib"
    return "config"
TASKS = {"1": {"t1": "checkout button blue", "t2": "product weight", "t3": "cart prices", "t4": "Acme stock integration"},
         "2": {"t5": "product image", "t6": "Acme stock callback", "t7": "vendor failure logs", "t8": "checkout tracking", "t9": "cart savings",
               "t10": "product page title", "t11": "packing slip", "t12": "Buy now for Lumen", "t13": "product caching", "t14": "checkout icon",
               "t15": "cart rate limit", "t16": "money types", "t17": "stock left", "t18": "free returns", "t19": "star rating", "t20": "order email"}}
REL = {"t1": "0009", "t2": "0014", "t3": "0021", "t4": "0027", "t5": "0010", "t6": "0028", "t7": "0007", "t8": "0018", "t9": "0024", "t10": "0036",
       "t11": "0026", "t12": "0015", "t13": "0011", "t14": "0016", "t15": "0029", "t16": "0002", "t17": "0023", "t18": "0017", "t19": "0037", "t20": "0035"}
LOOK = {"t1": ["0041", "0046", "0047", "0048", "0050"], "t2": ["0053", "0054", "0055", "0109"], "t3": ["0068", "0072", "0083"], "t4": ["0089", "0090", "0092", "0099"],
        "t5": ["0147", "0045"], "t6": ["0027", "0089"], "t7": ["0093", "0100"], "t8": ["0092", "0084"], "t9": ["0083", "0072"], "t10": ["0101", "0063"],
        "t11": ["0054", "0098"], "t12": ["0148", "0046"], "t13": ["0067", "0116"], "t14": ["0043", "0046"], "t15": ["0145"], "t16": ["0105", "0003"],
        "t17": ["0057"], "t18": ["0084", "0046"], "t19": ["0056"], "t20": ["0087"]}
def grp(arm):
    a = arm.replace("x150-", "")
    return "none" if a == "i0-none" else "index"
groups = collections.defaultdict(list)
for r in runs:
    t = r["task"].split("-")[0]
    for g in ("all", grp(r["arm"])):
        groups[(r["study"], r["model"], t, g)].append(r)
G = {}
for (s, m, t, g), rs in groups.items():
    n = len(rs)
    cnt = lambda key: collections.Counter(x for r in rs for x in r[key])
    files = [[f, c, area(f)] for f, c in cnt("files").most_common(30)]
    decs = [[d, c] for d, c in cnt("decs").most_common(25)]
    edited = [[f, c] for f, c in cnt("edited").most_common(12)]
    areas = {a: round(100 * sum(1 for r in rs if (r["decs"] if a == "dec" else any(area(f) == a for f in r["files"]))) / n) for a, _ in AREAS}
    G[f"{s}|{m}|{t}|{g}"] = {"n": n, "applied": sum(r["applied"] for r in rs), "files": files, "decs": decs, "edited": edited, "areas": areas,
                             "medFiles": st.median(len(r["files"]) for r in rs), "medDecs": st.median(len(r["decs"]) for r in rs)}
used = {d for v in G.values() for d, _ in v["decs"]} | set(REL.values()) | {x for l in LOOK.values() for x in l}
out = {"groups": G, "titles": {k: TITLES[k] for k in sorted(used) if k in TITLES}, "tasks": TASKS, "rel": REL, "look": LOOK, "areas": AREAS}
json.dump(out, open(H + "/explorer.json", "w"), separators=(",", ":"))
print("groups", len(G), "bytes", os.path.getsize(H + "/explorer.json"))
for k in ["1|sonnet|t1|all", "2|haiku|t19|index", "1|haiku|t4|none"]:
    v = G[k]; print("\n", k, "n", v["n"], "applied", v["applied"], "areas", v["areas"])
    print("  files", [(f, c) for f, c, _ in v["files"][:8]]); print("  decs", [(d, TITLES.get(d), c) for d, c in v["decs"][:6]]); print("  edited", v["edited"][:5])
