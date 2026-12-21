"""Parse xcodereleases/data Swift sources into xcode_releases.json (final releases only by default)."""
import re, sys, json, glob, os
src = sys.argv[1]; out = sys.argv[2]
rows = []
for f in sorted(glob.glob(os.path.join(src, "Sources/XCData/Xcode*.swift"))):
    t = open(f, encoding="utf-8").read()
    for blk in re.split(r"\n\s*Xcode\(number:", t)[1:]:
        num = re.match(r'\s*"([^"]+)"', blk).group(1)
        g = lambda p: (m.group(1) if (m := re.search(p, blk)) else None)
        kind = g(r"releaseKind:\s*\.(\w+)")
        date = re.search(r"date:\s*\((\d+),\s*(\d+),\s*(\d+)\)", blk)
        ios = re.findall(r'\.iOS\((?:number:\s*"([^"]*)")?[^)]*?(?:build:\s*"([^"]*)")?\)', blk)
        rows.append({
            "xcode": num, "build": g(r'build:\s*"([^"]+)"'), "kind": kind,
            "date": "%s-%02d-%02d" % tuple(int(x) for x in date.groups()) if date else None,
            "requires_macos": g(r'requires:\s*"([^"]+)"'),
            "ios_sdks": [n or b for n, b in ios if (n or b)],
            "swift": g(r'\.swift\(number:\s*"([^"]+)"'),
            "clang": g(r'\.clang\(number:\s*"([^"]+)"'),
            "download": g(r'\.xcode\("([^"]+)"'),
            "notes": g(r'\.notes\("([^"]+)"'),
        })
best = {}
for r in rows:
    if r["kind"] not in ("release", "gm"): continue
    cur = best.get(r["xcode"])
    if cur is None or (cur["kind"] == "gm" and r["kind"] == "release"): best[r["xcode"]] = r
rel = list(best.values())  # final builds: release, else GM (Apple shipped some versions as GM only)
json.dump({"source": "github.com/xcodereleases/data", "releases": rel}, open(out, "w"), indent=1)
print(len(rows), "entries,", len(rel), "final releases")
