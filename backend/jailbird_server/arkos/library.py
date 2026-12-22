"""Ask: what the site knows. A full-text index over the library folders (plain text, Markdown and HTML files) and
over the site's own history (day-log notes, events and repairs). A question always returns the passages it matched,
with their source. When a local model is configured it may write a short answer from those passages and nothing
else; with no model, or if the model fails, the passages are the answer.

The index is its own SQLite file (library.db) and can be rebuilt from the folders at any time.
"""
from __future__ import annotations

import html as htmllib
import re
import sqlite3
from pathlib import Path
from typing import Any, Optional

import httpx
from sqlmodel import select

from ..config import Settings
from ..models import LogNote, SiteEvent
from .util import clean, local

EXTS = {".md", ".markdown", ".txt", ".text", ".html", ".htm"}
MAX_FILE = 8_000_000
CHUNK = 1200
# Topics where a wrong summary can hurt someone: the source passages are shown first, the summary second.
CAREFUL = ("dose", "dosage", "medic", "bleed", "wound", "burn", "poison", "overdose", "fracture", "cpr", "infect",
           "volt", "wiring", "breaker", "inverter", "battery bank", "electr", "propane", "gas leak", "carbon monoxide",
           "chainsaw", "generator")
NOT_FOUND = "NOT IN THE LIBRARY"


def db_path(settings: Settings) -> Path:
    return settings.data_dir / "library.db"


def roots(settings: Settings) -> list[Path]:
    cfg = Settings.load(settings.data_dir).arkos or {}
    return [Path(p).expanduser() for p in cfg.get("library_dirs") or []] or [settings.data_dir / "library"]


def _connect(settings: Settings) -> sqlite3.Connection:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path(settings))
    con.execute("CREATE TABLE IF NOT EXISTS doc (id INTEGER PRIMARY KEY, path TEXT UNIQUE, title TEXT, mtime REAL, size INTEGER)")
    con.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT)")
    row = con.execute("SELECT v FROM meta WHERE k='fts'").fetchone()
    if row is None:
        try:
            con.execute("CREATE VIRTUAL TABLE IF NOT EXISTS chunk USING fts5(doc_id UNINDEXED, n UNINDEXED, heading, body)")
            fts = "1"
        except sqlite3.OperationalError:        # an SQLite built without FTS5: plain table, slower search
            con.execute("CREATE TABLE IF NOT EXISTS chunk (doc_id INTEGER, n INTEGER, heading TEXT, body TEXT)")
            fts = "0"
        con.execute("INSERT INTO meta VALUES ('fts', ?)", (fts,))
        con.commit()
    return con


def _fts(con: sqlite3.Connection) -> bool:
    return con.execute("SELECT v FROM meta WHERE k='fts'").fetchone()[0] == "1"


def _text_of(path: Path) -> str:
    raw = path.read_bytes()[:MAX_FILE].decode("utf-8", "replace")
    if path.suffix.lower() in (".html", ".htm"):
        raw = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", raw)
        raw = re.sub(r"(?i)<h([1-6])[^>]*>", lambda m: "\n" + "#" * int(m.group(1)) + " ", raw)
        raw = re.sub(r"(?i)<(br|/p|/div|/li|/tr|/h[1-6])[^>]*>", "\n", raw)
        raw = htmllib.unescape(re.sub(r"<[^>]+>", " ", raw))
    return raw


def chunks(text: str) -> list[tuple[str, str]]:
    """(heading, body) pieces of about CHUNK characters, split at headings and blank lines."""
    out: list[tuple[str, str]] = []
    heading, buf = "", ""

    def flush():
        nonlocal buf
        body = " ".join(buf.split())
        if body:
            out.append((heading, body))
        buf = ""

    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        if not para:
            continue
        m = re.match(r"^#{1,6}\s+(.*)", para)
        if m:
            flush()
            first, _, rest = para.partition("\n")
            heading = clean(first.lstrip("# "), 120)
            para = rest.strip()
            if not para:
                continue
        if len(buf) + len(para) > CHUNK and buf:
            flush()
        while len(para) > CHUNK * 2:              # one enormous paragraph
            buf = para[:CHUNK]
            flush()
            para = para[CHUNK:]
        buf += "\n" + para
    flush()
    return out


def index(settings: Settings, full: bool = False) -> dict[str, Any]:
    con = _connect(settings)
    seen, added, updated = set(), 0, 0
    known = {p: (i, m, z) for i, p, m, z in con.execute("SELECT id, path, mtime, size FROM doc")}
    if full:
        con.execute("DELETE FROM chunk")
        con.execute("DELETE FROM doc")
        known = {}
    missing_roots = []
    for root in roots(settings):
        if not root.is_dir():
            missing_roots.append(str(root))
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in EXTS:
                continue
            key = str(path)
            st = path.stat()
            seen.add(key)
            old = known.get(key)
            if old and old[1] == st.st_mtime and old[2] == st.st_size:
                continue
            try:
                text = _text_of(path)
            except OSError:
                continue
            pieces = chunks(text)
            m = re.search(r"(?m)^#{1,6}\s+(.+)$", text)
            first_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
            title = clean(m.group(1), 120) if m else (clean(first_line, 80) if path.suffix.lower() in (".txt", ".text") else "")
            title = title or path.stem.replace("_", " ").replace("-", " ")
            if old:
                con.execute("DELETE FROM chunk WHERE doc_id=?", (old[0],))
                con.execute("UPDATE doc SET title=?, mtime=?, size=? WHERE id=?", (title, st.st_mtime, st.st_size, old[0]))
                doc_id = old[0]
                updated += 1
            else:
                doc_id = con.execute("INSERT INTO doc (path, title, mtime, size) VALUES (?,?,?,?)",
                                     (key, title, st.st_mtime, st.st_size)).lastrowid
                added += 1
            con.executemany("INSERT INTO chunk (doc_id, n, heading, body) VALUES (?,?,?,?)",
                            [(doc_id, n, h, b) for n, (h, b) in enumerate(pieces)])
    removed = 0
    for key, (doc_id, _, _) in known.items():
        if key not in seen:
            con.execute("DELETE FROM chunk WHERE doc_id=?", (doc_id,))
            con.execute("DELETE FROM doc WHERE id=?", (doc_id,))
            removed += 1
    con.commit()
    out = status(settings, con)
    con.close()
    return {**out, "added": added, "updated": updated, "removed": removed, "missing_folders": missing_roots}


def status(settings: Settings, con: sqlite3.Connection | None = None) -> dict[str, Any]:
    own = con is None
    con = con or _connect(settings)
    docs = con.execute("SELECT COUNT(*) FROM doc").fetchone()[0]
    pieces = con.execute("SELECT COUNT(*) FROM chunk").fetchone()[0]
    fts = _fts(con)
    if own:
        con.close()
    return {"documents": docs, "passages": pieces, "full_text": fts, "folders": [str(r) for r in roots(settings)]}


def _terms(q: str) -> list[str]:
    return [t for t in re.findall(r"[A-Za-z0-9][A-Za-z0-9'\-]*", q.lower()) if len(t) > 1][:12]


STOP = {"the", "and", "for", "how", "what", "why", "when", "does", "do", "is", "are", "to", "of", "in", "on", "it",
        "my", "we", "can", "with", "from", "this", "that", "not", "no", "an", "be", "or", "if", "at", "by", "was"}


def search(settings: Settings, q: str, limit: int = 6) -> list[dict[str, Any]]:
    terms = [t for t in _terms(q) if t not in STOP] or _terms(q)
    if not terms:
        return []
    con = _connect(settings)
    rows: list[tuple] = []
    if _fts(con):
        for joiner in (" AND ", " OR "):
            expr = joiner.join('"' + t.replace('"', "") + '"' for t in terms)
            try:
                rows = con.execute(
                    "SELECT chunk.doc_id, chunk.n, chunk.heading, chunk.body, doc.title, doc.path FROM chunk "
                    "JOIN doc ON doc.id = chunk.doc_id WHERE chunk MATCH ? ORDER BY bm25(chunk) LIMIT ?", (expr, limit)).fetchall()
            except sqlite3.OperationalError:
                rows = []
            if rows:
                break
    else:
        where = " AND ".join("(lower(body) LIKE ? OR lower(heading) LIKE ?)" for _ in terms)
        args = [x for t in terms for x in (f"%{t}%", f"%{t}%")]
        rows = con.execute("SELECT chunk.doc_id, chunk.n, chunk.heading, chunk.body, doc.title, doc.path FROM chunk "
                           f"JOIN doc ON doc.id = chunk.doc_id WHERE {where} LIMIT ?", (*args, limit)).fetchall()
    con.close()
    return [{"kind": "library", "doc_id": d, "n": n, "heading": h, "title": t, "source": Path(p).name,
             "text": _around(b, terms)} for d, n, h, b, t, p in rows]


def _around(body: str, terms: list[str], width: int = 420) -> str:
    low = body.lower()
    hits = [low.find(t) for t in terms if low.find(t) >= 0]
    start = max(0, min(hits) - 80) if hits else 0
    piece = body[start:start + width]
    return ("... " if start else "") + piece + (" ..." if start + width < len(body) else "")


def site_history(s, q: str, limit: int = 4) -> list[dict[str, Any]]:
    """The site's own record: repairs, events and day-log notes that mention the question's words."""
    terms = [t for t in _terms(q) if t not in STOP]
    if not terms:
        return []
    out = []
    for e in s.exec(select(SiteEvent).order_by(SiteEvent.at.desc()).limit(2000)):
        blob = f"{e.title} {e.text} {e.equipment}".lower()
        score = sum(1 for t in terms if t in blob)
        if score:
            out.append((score, {"kind": "site", "title": f"{e.kind.capitalize()} log, {local(e.at, '%d %b %Y')}",
                                "heading": e.title, "text": e.text or e.title, "source": e.who or "site log"}))
    for n in s.exec(select(LogNote).order_by(LogNote.at.desc()).limit(2000)):
        score = sum(1 for t in terms if t in n.text.lower())
        if score:
            out.append((score, {"kind": "site", "title": f"Day log, {local(n.at, '%d %b %Y')}", "heading": "",
                                "text": n.text, "source": n.who}))
    out.sort(key=lambda x: -x[0])
    return [r for _, r in out[:limit]]


def careful(q: str) -> bool:
    low = q.lower()
    return any(w in low for w in CAREFUL)


def model_answer(cfg: dict, q: str, passages: list[dict[str, Any]], client: httpx.Client | None = None) -> Optional[str]:
    """Ask a local model (any server that speaks the OpenAI chat API, e.g. llama.cpp or Ollama) to answer from the
    passages only. Returns None when no model is set, on any failure, or when the model says the answer is not there."""
    m = cfg.get("model") or {}
    if not m.get("url") or not passages:
        return None
    numbered = "\n\n".join(f"[{i + 1}] {p['title']}{' - ' + p['heading'] if p['heading'] else ''}\n{p['text']}"
                           for i, p in enumerate(passages))
    body = {
        "model": m.get("name") or "local", "temperature": 0, "max_tokens": int(m.get("max_tokens", 300)),
        "messages": [
            {"role": "system", "content":
                "You answer questions for people at a remote site using ONLY the numbered passages given. "
                "Answer in at most four short sentences. Cite the passages you used like [1]. "
                f"If the passages do not contain the answer, reply exactly: {NOT_FOUND}. Never use outside knowledge."},
            {"role": "user", "content": f"Passages:\n{numbered}\n\nQuestion: {q}"}],
    }
    headers = {"Authorization": f"Bearer {m['key']}"} if m.get("key") else {}
    own = client is None
    client = client or httpx.Client(timeout=float(m.get("timeout", 60)))
    try:
        r = client.post(m["url"].rstrip("/") + "/v1/chat/completions", json=body, headers=headers)
        r.raise_for_status()
        text = (r.json()["choices"][0]["message"]["content"] or "").strip()
    except Exception:
        return None
    finally:
        if own:
            client.close()
    if not text or NOT_FOUND in text.upper():
        return None
    return text[:1500]


def ask(settings: Settings, s, q: str, client: httpx.Client | None = None) -> dict[str, Any]:
    q = clean(q, 300)
    cfg = Settings.load(settings.data_dir).arkos or {}
    found = site_history(s, q) + search(settings, q)
    answer = model_answer(cfg, q, found, client) if found else None
    name = (cfg.get("model") or {}).get("name") or "local model"
    return {"question": q, "answer": answer, "passages": found, "careful": careful(q),
            "answered_by": f"server model ({name})" if answer else "search only",
            "found": bool(found)}


def document(settings: Settings, doc_id: int) -> Optional[dict[str, Any]]:
    con = _connect(settings)
    row = con.execute("SELECT title, path FROM doc WHERE id=?", (doc_id,)).fetchone()
    if not row:
        con.close()
        return None
    parts = con.execute("SELECT n, heading, body FROM chunk WHERE doc_id=? ORDER BY CAST(n AS INTEGER)", (doc_id,)).fetchall()
    con.close()
    return {"title": row[0], "source": Path(row[1]).name, "parts": [{"n": n, "heading": h, "body": b} for n, h, b in parts]}
