// ARK: one chunk of the Saurik/Telesphoreo APT snapshot, zipped (store) in-page and downloaded once.
window.__runSaurik = (CI) => {
  window.__z = {ci: CI, phase: "crawl", done: 0, total: 0, bytes: 0, errors: [], finished: false};
  (async () => {
    const files = [], seen = new Set(), units = {K: 1024, M: 1048576, G: 1073741824}, B = "https://apt.saurik.com";
    async function walk(path, depth) {
      if (seen.has(path) || depth > 8) return; seen.add(path);
      let html; try { html = await (await fetch(B + path)).text(); } catch (e) { return; }
      const doc = new DOMParser().parseFromString(html, "text/html");
      for (const tr of doc.querySelectorAll("tr")) {
        const a = tr.querySelector("a[href]"); if (!a) continue; const h = a.getAttribute("href");
        if (!h || h.startsWith("?") || h.startsWith("/") || h.includes("://")) continue;
        const tds = [...tr.querySelectorAll("td")].map(t => t.textContent.trim());
        if (h.endsWith("/")) await walk(path + h, depth + 1);
        else { const m = /^([\d.]+)([KMG]?)$/.exec(tds[3] || ""); files.push({path: (path + h).replace(/\/\.\//g, "/"), bytes: m ? parseFloat(m[1]) * (units[m[2]] || 1) : null}); }
      }
    }
    await walk("/", 0);
    const all = [...new Map(files.map(f => [f.path, f])).values()].sort((a, b) => a.path < b.path ? -1 : 1);
    const cut = (list, max) => { const out = []; let cur = [], sz = 0; for (const f of list) { const b = f.bytes || 1e5; if (sz + b > max && cur.length) { out.push(cur); cur = []; sz = 0; } cur.push(f); sz += b; } if (cur.length) out.push(cur); return out; };
    const done0 = new Set(cut(all, 1.3e9)[0].map(f => f.path));
    const chunks = cut(all.filter(f => !done0.has(f.path)), 3.5e8);
    const list = chunks[CI].map(f => f.path), N = chunks.length;
    const label = `saurik-telesphoreo-apt-2026-12-21-b${String(CI + 1).padStart(2, "0")}of${N}`;
    Object.assign(window.__z, {phase: "fetch", label, total: list.length, nchunks: N, sizes: chunks.map(c => c.length)});
    const T = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; T[n] = c >>> 0; }
    const crc32 = (u) => { let c = 0xFFFFFFFF; for (let i = 0; i < u.length; i++) c = T[(c ^ u[i]) & 0xFF] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; };
    const enc = new TextEncoder(); const parts = [], central = []; let offset = 0, count = 0; const man = [];
    const hex = (b) => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join("");
    function add(name, data) { const nb = enc.encode(name), crc = crc32(data);
      const h = new DataView(new ArrayBuffer(30)); h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true);
      h.setUint32(14, crc, true); h.setUint32(18, data.length, true); h.setUint32(22, data.length, true); h.setUint16(26, nb.length, true);
      parts.push(h.buffer, nb, data);
      const cd = new DataView(new ArrayBuffer(46)); cd.setUint32(0, 0x02014b50, true); cd.setUint16(4, 20, true); cd.setUint16(6, 20, true); cd.setUint16(8, 0x0800, true);
      cd.setUint32(16, crc, true); cd.setUint32(20, data.length, true); cd.setUint32(24, data.length, true); cd.setUint16(28, nb.length, true); cd.setUint32(42, offset, true);
      central.push(cd.buffer, nb); offset += 30 + nb.length + data.length; count++; }
    async function get(p) {
      const urls = p.endsWith(".deb") ? ["https://cache.saurik.com" + p, B + p] : [B + p, "https://cache.saurik.com" + p];
      let last;
      for (const u of urls) { try { const ac = new AbortController(); const t = setTimeout(() => ac.abort(), 180000);
          const r = await fetch(u, {signal: ac.signal}); if (!r.ok) throw new Error("HTTP " + r.status);
          const b = new Uint8Array(await r.arrayBuffer()); clearTimeout(t); return b; } catch (e) { last = e; } }
      throw last;
    }
    for (let i = 0; i < list.length; i += 6) {
      await Promise.all(list.slice(i, i + 6).map(async p => {
        for (let attempt = 0; attempt < 3; attempt++) {
          try { const u = await get(p); man.push(hex(await crypto.subtle.digest("SHA-256", u)) + "  saurik" + p); add("saurik" + p, u); window.__z.bytes += u.length; break; }
          catch (e) { if (attempt === 2) window.__z.errors.push(p + " " + e.message); }
        }
        window.__z.done++;
      }));
    }
    man.sort(); add(`saurik/MANIFEST-${label}.sha256`, enc.encode(man.join("\n") + "\n"));
    if (window.__z.errors.length) add(`saurik/ERRORS-${label}.txt`, enc.encode(window.__z.errors.join("\n") + "\n"));
    const cdSize = central.reduce((a, b) => a + (b.byteLength ?? b.length), 0);
    const end = new DataView(new ArrayBuffer(22)); end.setUint32(0, 0x06054b50, true); end.setUint16(8, count, true); end.setUint16(10, count, true);
    end.setUint32(12, cdSize, true); end.setUint32(16, offset, true);
    const blob = new Blob([...parts, ...central, end.buffer], {type: "application/zip"});
    window.__z.zipMB = (blob.size / 1e6).toFixed(1);
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.id = "dl"; a.download = label + ".zip";
    a.textContent = "DOWNLOAD " + a.download; a.style.cssText = "display:block;font-size:30px;padding:40px;background:#3f6;color:#000";
    document.body.prepend(a); a.click(); window.__z.finished = true;
  })();
  return "started chunk " + CI;
};
