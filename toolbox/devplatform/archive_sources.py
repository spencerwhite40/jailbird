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

def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()

def write(rel, text, origin, retrieved=None, commit=None, kind="doc"):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)
    index.append({"file": rel, "origin": origin, "retrieved": retrieved, "commit": commit, "kind": kind, "sha256": sha(p), "bytes": os.path.getsize(p)})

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
    text = H2T.handle(str(main)).strip()
    if len(text) < 1500 and soup.body is not None:
        text = H2T.handle(str(soup.body)).strip()
    return "Source: %s\n\n" % url + text + "\n"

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
    ("theos_theos/makefiles/targets/Darwin", "*.mk", "theos-targets", "https://github.com/theos/theos"),
    ("ProcursusTeam_Procursus", "Makefile", "procursus", "https://github.com/ProcursusTeam/Procursus"),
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


# ---------- round 2 captures (only if present) ----------
def cap(name):
    p = os.path.join(CAP, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None

b2 = cap("jb_apple_bundle2.json")
if b2:
    h = b2["pages"]["https://developer.apple.com/support/xcode/"]
    soup = BeautifulSoup(h, "html.parser")
    table = []
    for t in soup.find_all("table"):
        rows = [[c.get_text(" ", strip=True).replace("\xa0", " ") for c in r.find_all(["td", "th"])] for r in t.find_all("tr")]
        hdr = rows[0]
        for r in rows[1:]:
            if len(r) == len(hdr): table.append(dict(zip(hdr, r)))
    md = ["# Apple: Xcode minimum requirements and supported SDKs", "", "Source: https://developer.apple.com/support/xcode/", "Retrieved: %s" % b2["retrieved"], "",
          "| " + " | ".join(table[0].keys()) + " |", "|" + "---|" * len(table[0])]
    md += ["| " + " | ".join(v.replace("|", "/") for v in r.values()) + " |" for r in table]
    write("apple/support-xcode.md", "\n".join(md) + "\n\n---\n\nFull page text:\n\n" + html_md(h, "https://developer.apple.com/support/xcode/"), "https://developer.apple.com/support/xcode/", b2["retrieved"])
    write("apple/support-xcode.json", json.dumps(table, indent=1, ensure_ascii=False), "https://developer.apple.com/support/xcode/", b2["retrieved"], kind="data")
    for k, j in b2["docc"].items():
        if isinstance(j, dict):
            url = "https://developer.apple.com/documentation/" + k
            write("apple/docc/%s.md" % k, "Source: %s\nRetrieved: %s\n\n" % (url, b2["retrieved"]) + docc_md(k, j), url, b2["retrieved"])

wb = cap("jb_wayback_swiftblog.json")
if wb:
    for url, v in wb["pages"].items():
        write("apple/swift-blog-2014-id2-compatibility.md", "Snapshot: %s\n" % v["snapshot"] + html_md(v["html"], url), url, "2014-07-23 (Wayback snapshot)")

# Apple Developer Forums: question + every reply from the page's QAPage JSON-LD, authors/badges from the HTML
fo_path = os.path.join(CAP, "jb_apple_forums.json")
if os.path.exists(fo_path):
    fo = json.load(open(fo_path, encoding="utf-8"))
    rule_of = {}
    for q, v in fo["search"].items():
        for i in v["ids"]: rule_of.setdefault(i, set()).add(v["rule"])
    idx = []
    for tid, t in sorted(fo["threads"].items(), key=lambda kv: int(kv[0])):
        soup = BeautifulSoup(t["html"], "html.parser")
        title = (soup.select_one("h1") or soup.select_one("title")).get_text(" ", strip=True)
        posts = []
        for sec in soup.select("section.content-post"):
            a = sec.select_one(".content-post-author-name")
            badges = sorted({b.get_text(" ", strip=True) for b in sec.select('[class*="badge"], .author-name-group span') if b.get_text(strip=True)})
            body = sec.select_one(".post-content") or sec.select_one(".content")
            when = sec.select_one("time")
            posts.append({"author": a.get_text(" ", strip=True) if a else "?", "apple": "Apple" in badges, "accepted": "Accepted Answer" in badges,
                          "badges": [b for b in badges if b not in ("OP",)], "date": when.get("datetime") if when else None,
                          "text": H2T.handle(str(body)).strip() if body else ""})
        rules_t = sorted(rule_of.get(tid, set()) | {t.get("rule")} - {None})
        md = ["# %s" % title, "", "Source: %s" % t["url"], "Retrieved: %s" % fo["retrieved"], "Relevant rules: %s" % ", ".join(rules_t), "Found by searches: %s" % "; ".join(sorted(set(t["queries"]))), ""]
        for i, p_ in enumerate(posts):
            tag = (" — **Apple (%s)**" % ", ".join(b for b in p_["badges"] if b != "Apple") if p_["apple"] else "") + (" — ✅ accepted answer" if p_["accepted"] else "")
            md += ["## %s: %s%s%s" % ("Question" if i == 0 else "Reply %d" % i, p_["author"], tag, (" — " + p_["date"]) if p_["date"] else ""), "", p_["text"], ""]
        rel = "forums/apple/%s.md" % tid
        write(rel, "\n".join(md), t["url"], fo["retrieved"], kind="forum")
        idx.append({"thread": tid, "title": title, "file": rel, "rules": rules_t, "apple_posts": sum(p_["apple"] for p_ in posts), "accepted_by_apple": any(p_["apple"] and p_["accepted"] for p_ in posts), "posts": len(posts)})
    write("forums/apple/INDEX.json", json.dumps(idx, indent=1), "https://developer.apple.com/forums", fo["retrieved"], kind="data")

# GitHub issue discussions (developers of Theos, palera1n, Dopamine, roothide, Procursus)
gi = "/tmp/ghs/issues.json"
if os.path.exists(gi):
    issues = json.load(open(gi))
    gidx = []
    for url, it in issues.items():
        key = url.split("github.com/")[1].replace("/issues/", "_").replace("/", "_")
        cf = os.path.join("/tmp/ghs/c", url.split("github.com/")[1].replace("/", "_") + "_comments.json")
        comments = json.load(open(cf)) if os.path.exists(cf) else []
        if isinstance(comments, dict): comments = []
        md = ["# %s" % it["title"], "", "Source: %s" % url, "State: %s · opened %s by %s" % (it["state"], it["created"], it["user"]), "Relevant rules: %s" % ", ".join(sorted(set(it["rules"]))), "", "## Issue (%s)" % it["user"], "", it["body"] or "", ""]
        for c in comments:
            md += ["## %s (%s) — %s" % (c["user"]["login"], c.get("author_association", ""), c["created_at"]), "", c.get("body") or "", ""]
        rel = "forums/github/%s.md" % key
        write(rel, "\n".join(md), url, "2026-12-21", kind="forum")
        gidx.append({"issue": url, "title": it["title"], "file": rel, "rules": sorted(set(it["rules"])), "comments": len(comments), "comments_complete": len(comments) == it["comments_count"]})
    write("forums/github/INDEX.json", json.dumps(gidx, indent=1), "https://github.com", "2026-12-21", kind="data")

pw = cap("jb_theapplewiki_platforms.json")
if pw:
    for title, p_ in sorted(pw["pages"].items()):
        url = "https://theapplewiki.com/wiki/" + title.replace(" ", "_")
        sub = "dev" if title.startswith("Dev:") else "main"
        write("theapplewiki/%s/%s.wiki" % (sub, slug(title.replace("Dev:", ""))), "Source: %s\nRevision: %s (%s)\nRetrieved: %s\n\n%s\n" % (url, p_["revid"], p_["timestamp"], pw["retrieved"], p_["wikitext"]), url, pw["retrieved"])

# Theme engines: their own repos/package indexes
te = []
an = os.path.join(SRC, "AnemoneTeam_anemone/repo/Packages.bz2")
if os.path.exists(an):
    import bz2
    write("theme-engines/anemone-repo-Packages.txt", "Source: https://github.com/AnemoneTeam/anemone (repo/Packages.bz2, Anemone's official APT repo)\nCommit: %s\n\n" % git_meta(os.path.join(SRC, "AnemoneTeam_anemone")) + bz2.open(an).read().decode("utf-8", "replace"), "https://github.com/AnemoneTeam/anemone", commit=git_meta(os.path.join(SRC, "AnemoneTeam_anemone")))
for f, dest in (("AnemoneTeam_Anemone-OSS/README.md", "theme-engines/anemone-oss-README.md"), ("AnemoneTeam_Anemone-OSS/Makefile", "theme-engines/anemone-oss-Makefile")):
    pth = os.path.join(SRC, f)
    if os.path.exists(pth): write(dest, "Source: https://github.com/AnemoneTeam/Anemone-OSS/blob/master/%s\n\n" % f.split("/", 1)[1] + open(pth).read(), "https://github.com/AnemoneTeam/Anemone-OSS", commit=git_meta(os.path.join(SRC, "AnemoneTeam_Anemone-OSS")))
od = cap("jb_repo_odyssey.json")
if od: write("theme-engines/odyssey-repo-Packages.txt", "Source: %sPackages (Anemone 3's publishing repo)\nRetrieved: %s\n\n%s\n\n--- Release ---\n%s" % (od["repo"], od["retrieved"], od["Packages"], od["Release"]), od["repo"], od["retrieved"])
ch = cap("jb_chariz_snowboard.json")
if ch:
    for u, h in ch["pages"].items():
        if u.endswith("/get/snowboard"): write("theme-engines/chariz-snowboard.md", html_md(h, u), u, ch["retrieved"])
        else: write("theme-engines/chariz-snowboard-depiction.json", h, u, ch["retrieved"], kind="data")
ca = cap("jb_canister_theme_engines.json")
if ca: write("theme-engines/canister-index.json", json.dumps(ca, indent=1), ca["source"], ca["retrieved"], kind="data")

# ---------- secondary sources (kept until the primary page is captured) ----------
SEC = os.path.join(os.path.dirname(OUT), "secondary_sources")
for f in sorted(glob.glob(os.path.join(SEC, "*.md"))):
    write("secondary/" + os.path.basename(f), open(f, encoding="utf-8").read(), "see file header", kind="secondary")

# ---------- Xcode release table (xcodereleases/data) ----------
shutil.copy(os.path.join(os.path.dirname(OUT), "xcode_releases.json"), os.path.join(OUT, "xcodereleases_xcode_releases.json"))
index.append({"file": "xcodereleases_xcode_releases.json", "origin": "https://github.com/xcodereleases/data", "commit": git_meta(os.path.join(SRC, "xcodereleases_data")), "kind": "data", "sha256": sha(os.path.join(OUT, "xcodereleases_xcode_releases.json"))})

json.dump(index, open(os.path.join(OUT, "SOURCES.json"), "w"), indent=1)
groups = {}
for e in index: groups.setdefault(e["file"].split("/")[0], []).append(e)
md = ["# Dev-platform source archive", "", "The literal documentation behind every rule in `../RULES.md`. Stored whole (DocC JSON and HTML converted to Markdown, wikitext as-is). Each file starts with its origin URL. Checksums and commits: `SOURCES.json`.", "", "| Collection | Files | Origin |", "|---|---|---|"]
for g, es in sorted(groups.items()):
    md.append("| `%s/` | %d | %s |" % (g, len(es), es[0]["origin"].split("/blob/")[0] if "/blob/" in es[0]["origin"] else es[0]["origin"].split("/wiki/")[0]))
md += ["", "Total: %d files, %.1f MB." % (len(index), sum(e.get("bytes", 0) for e in index) / 1e6)]
open(os.path.join(OUT, "SOURCES.md"), "w").write("\n".join(md) + "\n")
print(len(index), "files")
