"""Build toolbox/devplatform/sources/: the literal documentation behind every dev-platform rule.

Usage: python3 -I archive_sources.py <captures_dir> <src_dir> <out_dir>
  captures_dir: the browser captures (jb_*.json) taken through Spencer's Chrome
  src_dir:      git clones (theos.dev, roothide, ellekit, libroot, libhooker, allemande, swift, xcodereleases, Sileo, Zebra, Procursus)
Every archived file gets an entry in SOURCES.json / SOURCES.md: origin URL, commit or retrieval time, sha256.
Nothing is summarised here: documents are stored whole, converted only from JSON/HTML to readable text.
"""
import sys, os, json, re, hashlib, shutil, subprocess, glob
import html2text
from bs4 import BeautifulSoup

CAP, SRC, OUT = sys.argv[1:4]
index = []

def h(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()

def write(rel, text, origin, retrieved=None, commit=None, kind="doc"):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)
    index.append({"file": rel, "origin": origin, "retrieved": retrieved, "commit": commit, "kind": kind, "sha256": h(p), "bytes": os.path.getsize(p)})

def slug(s): return re.sub(r"[^A-Za-z0-9._-]+", "_", s).strip("_")[:120]

# ---------- DocC JSON -> Markdown ----------
def inline(items, refs):
    out = []
    for x in items or []:
        t = x.get("type")
        if t == "text": out.append(x.get("text", ""))
        elif t == "codeVoice": out.append("`%s`" % x.get("code", ""))
        elif t in ("emphasis",): out.append("*%s*" % inline(x.get("inlineContent"), refs))
        elif t in ("strong",): out.append("**%s**" % inline(x.get("inlineContent"), refs))
        elif t == "reference":
            r = refs.get(x.get("identifier"), {})
            title = r.get("title") or x.get("identifier", "")
            url = r.get("url", "")
            if url.startswith("/"): url = "https://developer.apple.com" + url
            out.append("[%s](%s)" % (title, url) if url else title)
        elif t == "link": out.append("[%s](%s)" % (x.get("title", x.get("destination", "")), x.get("destination", "")))
        elif t == "newTerm": out.append(inline(x.get("inlineContent"), refs))
        elif "inlineContent" in x: out.append(inline(x["inlineContent"], refs))
    return "".join(out)

def blocks(items, refs, depth=0):
    out = []
    for b in items or []:
        t = b.get("type")
        if t == "heading": out.append("\n" + "#" * min(6, b.get("level", 2) + 1) + " " + b.get("text", "") + "\n")
        elif t == "paragraph": out.append(inline(b.get("inlineContent"), refs) + "\n")
        elif t in ("unorderedList", "orderedList"):
            for i, it in enumerate(b.get("items", []), 1):
                body = blocks(it.get("content"), refs, depth + 1).strip().replace("\n", "\n" + "  " * (depth + 1))
                out.append("  " * depth + ("%d. " % i if t == "orderedList" else "- ") + body)
            out.append("")
        elif t == "codeListing": out.append("```%s\n%s\n```\n" % (b.get("syntax") or "", "\n".join(b.get("code", []))))
        elif t == "aside": out.append("> **%s:** %s\n" % (b.get("name") or b.get("style", "Note"), blocks(b.get("content"), refs).strip().replace("\n", "\n> ")))
        elif t == "table":
            rows = b.get("rows", [])
            for ri, row in enumerate(rows):
                out.append("| " + " | ".join(blocks(c, refs).strip().replace("\n", " ") for c in row) + " |")
                if ri == 0: out.append("|" + "---|" * len(row))
            out.append("")
        elif "content" in b: out.append(blocks(b["content"], refs, depth))
    return "\n".join(out)

def docc_md(key, j):
    refs = j.get("references", {})
    meta = j.get("metadata", {})
    parts = ["# " + (meta.get("title") or key), ""]
    if meta.get("platforms"):
        parts.append("Availability: " + ", ".join("%s %s+%s" % (p.get("name"), p.get("introducedAt"), " (deprecated %s)" % p["deprecatedAt"] if p.get("deprecatedAt") else "") for p in meta["platforms"]) + "\n")
    if j.get("abstract"): parts.append(inline(j["abstract"], refs) + "\n")
    for sec in j.get("primaryContentSections", []):
        parts.append(blocks(sec.get("content"), refs))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(parts)).strip() + "\n"

H2T = html2text.HTML2Text(); H2T.body_width = 0; H2T.ignore_images = True

def html_md(html, url):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "noscript", "svg"]): tag.decompose()
    main = soup.find("article") or soup.find("main") or soup.find(id="contents") or soup.body or soup
    return "Source: %s\n\n" % url + H2T.handle(str(main)).strip() + "\n"

# ---------- Apple (captured via Chrome) ----------
ab = json.load(open(os.path.join(CAP, "jb_apple_docs_bundle.json"), encoding="utf-8"))
for key, j in sorted(ab["docc"].items()):
    url = "https://developer.apple.com/documentation/" + key
    write("apple/docc/%s.md" % key, "Source: %s\nRetrieved: %s\n\n" % (url, ab["retrieved"]) + docc_md(key, j), url, ab["retrieved"])
for url, html in ab["archive"].items():
    if not html or html.startswith(("HTTP", "ERR")): continue
    if len(BeautifulSoup(html, "html.parser").get_text(strip=True)) < 500: continue  # moved/retired page: Apple serves a stub
    write("apple/archive/%s.md" % slug(url.split("/library/archive/")[-1].replace(".html", "")), html_md(html, url), url, ab["retrieved"])

fa = json.load(open(os.path.join(CAP, "jb_apple_framework_availability.json"), encoding="utf-8"))
fa2 = json.load(open(os.path.join(CAP, "jb_apple_framework_availability_2.json"), encoding="utf-8"))
avail = {}
for d in (fa, fa2):
    for k, v in d["frameworks"].items():
        avail[k] = {"title": v.get("title"), "abstract": v.get("abstract"), "platforms": v.get("platforms")}
lines = ["# Apple framework availability (iOS / iPadOS)", "", "Source: DocC metadata at https://developer.apple.com/tutorials/data/documentation/<framework>.json, retrieved %s." % fa["retrieved"], "Rule: code that links a framework cannot run on an iOS older than its iOS 'introducedAt'. Deprecated-at is when Apple stopped recommending it, not when it stopped working.", "", "| Framework | iOS introduced | iOS deprecated | Abstract |", "|---|---|---|---|"]
for k, v in sorted(avail.items(), key=lambda kv: (kv[1]["title"] or kv[0]).lower()):
    ios = next((p for p in (v["platforms"] or []) if p.get("name") == "iOS"), {})
    lines.append("| %s | %s | %s | %s |" % (v["title"] or k, ios.get("introducedAt", "?"), ios.get("deprecatedAt", ""), (v["abstract"] or "").replace("|", "/")))
write("apple/FRAMEWORK_AVAILABILITY.md", "\n".join(lines) + "\n", "https://developer.apple.com/documentation", fa["retrieved"])
write("apple/framework_availability.json", json.dumps(avail, indent=1), "https://developer.apple.com/documentation", fa["retrieved"], kind="data")

# ---------- The Apple Wiki (incl. former iphonedev.wiki Dev: namespace) ----------
w = json.load(open(os.path.join(CAP, "jb_theapplewiki_dev_bundle.json"), encoding="utf-8"))
for title, p in sorted(w["pages"].items()):
    url = "https://theapplewiki.com/wiki/" + title.replace(" ", "_")
    sub = "dev" if title.startswith("Dev:") else "main"
    write("theapplewiki/%s/%s.wiki" % (sub, slug(title.replace("Dev:", ""))), "Source: %s\nRevision: %s (%s)\nRetrieved: %s\n\n%s\n" % (url, p["revid"], p["timestamp"], w["retrieved"], p["wikitext"]), url, w["retrieved"])

# ---------- Let's Encrypt + swift.org ----------
for fn, sub in (("jb_letsencrypt_bundle.json", "letsencrypt"), ("jb_swiftorg_bundle (1).json", "swift.org")):
    d = json.load(open(os.path.join(CAP, fn), encoding="utf-8"))
    for url, html in d["pages"].items():
        if not isinstance(html, str) or html.startswith(("HTTP", "ERR")) or len(html) < 200: continue
        write("%s/%s.md" % (sub, slug(url.rstrip("/").split("/")[-1])), html_md(html, url), url, d["retrieved"])

# ---------- git-hosted docs (copied whole) ----------
def git_meta(repo):
    return subprocess.run(["git", "-C", repo, "log", "-1", "--format=%H %cs"], capture_output=True, text=True).stdout.strip()

GIT = [
    ("theos_theos.dev/docs", "*.md", "theos.dev", "https://github.com/theos/theos.dev"),
    ("roothide_Developer", "*.md", "roothide", "https://github.com/roothide/Developer"),
    ("evelyneee_ellekit", "*.md", "ellekit", "https://github.com/evelyneee/ellekit"),
    ("evelyneee_ellekit/launchd-plist", "*.md", "ellekit/launchd-plist", "https://github.com/evelyneee/ellekit"),
    ("opa334_libroot", "*.md", "libroot", "https://github.com/opa334/libroot"),
    ("coolstar_libhooker", "*.md", "libhooker", "https://github.com/coolstar/libhooker"),
    ("p0358_allemande", "*.md", "allemande", "https://github.com/p0358/allemande"),
    ("PoomSmart_cyarchfix", "*.md", "cyarchfix", "https://github.com/PoomSmart/cyarchfix"),
    ("ProcursusTeam_Procursus", "*.md", "procursus", "https://github.com/ProcursusTeam/Procursus"),
    ("zbrateam_Zebra", "README.md", "zebra", "https://github.com/zbrateam/Zebra"),
    ("Sileo_Sileo", "README.md", "sileo", "https://github.com/Sileo/Sileo"),
    ("opa334_Dopamine", "*.md", "dopamine", "https://github.com/opa334/Dopamine"),
    ("palera1n_palera1n", "README.md", "palera1n", "https://github.com/palera1n/palera1n"),
    ("palera1n_palera1n/docs", "palera1n.1", "palera1n", "https://github.com/palera1n/palera1n"),
    ("apple_swift/docs", "ABIStabilityManifesto.md", "swift", "https://github.com/apple/swift"),
    ("apple_swift/docs", "LibraryEvolution.rst", "swift", "https://github.com/apple/swift"),
    ("apple_swift/docs", "LibraryEvolutionManifesto.md", "swift", "https://github.com/apple/swift"),
    ("apple_swift/docs", "Runtime.md", "swift", "https://github.com/apple/swift"),
    ("apple_swift/docs/ABI", "*.md", "swift/ABI", "https://github.com/apple/swift"),
    ("apple_swift/docs/ABI", "*.rst", "swift/ABI", "https://github.com/apple/swift"),
    ("theos_headers", "rootless.h", "theos-headers", "https://github.com/theos/headers"),
    ("theos_headers", "substrate.h", "theos-headers", "https://github.com/theos/headers"),
    ("coolstar_libhooker/substrate-shim", "*.c", "libhooker", "https://github.com/coolstar/libhooker"),
]
for d, pat, dest, url in GIT:
    base = os.path.join(SRC, d)
    repo = os.path.join(SRC, d.split("/")[0])
    meta = git_meta(repo)
    for f in sorted(glob.glob(os.path.join(base, pat))):
        rel = "%s/%s" % (dest, os.path.basename(f))
        text = open(f, encoding="utf-8", errors="replace").read()
        sub = os.path.relpath(f, repo)
        write(rel, text, "%s/blob/%s/%s" % (url, meta.split()[0], sub), commit=meta)

# Sileo / Zebra / Theos deployment targets, read straight from their project files (data, verified)
facts = {}
for repo, name in (("Sileo_Sileo", "Sileo"), ("zbrateam_Zebra", "Zebra")):
    tg = sorted(set(re.findall(r"IPHONEOS_DEPLOYMENT_TARGET = ([0-9.]+)", "".join(open(p).read() for p in glob.glob(os.path.join(SRC, repo, "*.xcodeproj/project.pbxproj"))))), key=lambda v: [int(x) for x in v.split(".")])
    facts[name] = {"IPHONEOS_DEPLOYMENT_TARGET values in project.pbxproj": tg, "commit": git_meta(os.path.join(SRC, repo))}
write("package-managers/deployment_targets.json", json.dumps(facts, indent=1), "project.pbxproj of Sileo and Zebra", kind="data")

# ---------- secondary sources (kept until the primary page is captured) ----------
SEC = os.path.join(os.path.dirname(OUT), "secondary_sources")
for f in sorted(glob.glob(os.path.join(SEC, "*.md"))):
    write("secondary/" + os.path.basename(f), open(f, encoding="utf-8").read(), "see file header", kind="secondary")

# ---------- Xcode release table (xcodereleases/data) ----------
shutil.copy(os.path.join(os.path.dirname(OUT), "xcode_releases.json"), os.path.join(OUT, "xcodereleases_xcode_releases.json"))
index.append({"file": "xcodereleases_xcode_releases.json", "origin": "https://github.com/xcodereleases/data", "commit": git_meta(os.path.join(SRC, "xcodereleases_data")), "kind": "data", "sha256": h(os.path.join(OUT, "xcodereleases_xcode_releases.json"))})

json.dump(index, open(os.path.join(OUT, "SOURCES.json"), "w"), indent=1)
groups = {}
for e in index: groups.setdefault(e["file"].split("/")[0], []).append(e)
md = ["# Dev-platform source archive", "", "The literal documentation behind every rule in `../RULES.md`. Stored whole (DocC JSON and HTML converted to Markdown, wikitext as-is). Each file starts with its origin URL. Checksums and commits: `SOURCES.json`.", "", "| Collection | Files | Origin |", "|---|---|---|"]
for g, es in sorted(groups.items()):
    md.append("| `%s/` | %d | %s |" % (g, len(es), es[0]["origin"].split("/blob/")[0] if "/blob/" in es[0]["origin"] else es[0]["origin"].split("/wiki/")[0]))
md += ["", "Total: %d files, %.1f MB." % (len(index), sum(e.get("bytes", 0) for e in index) / 1e6)]
open(os.path.join(OUT, "SOURCES.md"), "w").write("\n".join(md) + "\n")
print(len(index), "files")
