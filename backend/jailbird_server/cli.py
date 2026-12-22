"""jailbird <command>

  init                     create the data folder, master key, home CA + server cert, first admin token
  serve [--no-legacy]      run the server (HTTPS :8443 + legacy HTTP :8080)
  token create LABEL       new admin token (printed once, saved to the OS keychain for this user)
  token list | token revoke ID
  device enroll NAME [--udid U] [--platform ios]   enroll a device, print its secret once
  device pair [--name N] [--ttl MIN]   one-time pairing code for `ark enroll` on a device (JBP1)
  device list [SELECTOR]
  repo status              published + staged packages
  repo build SOURCE [--scheme S ...] [--publish] [--dry-run]
                           build a theme (theme.json) or package (package.json) folder for every scheme
  repo add FILE.deb [--publish]    stage (and publish) a prebuilt .deb
  repo publish [FILE ...]  publish staged packages and regenerate Packages/Release
  repo remove PACKAGE [--version V] [--arch A]   move published .debs to trash/ and regenerate
  vault import FOLDER [--accept-unknown] [--dry-run]   hash-check files against toolbox/vault/vault_index.json
  vault search WORDS | vault verify | vault fetch SHA256 DEST
  desktop [--port P] [--no-browser]   ARK Command Center on this machine (local web app, opens your browser)
  cert regen               re-issue the server certificate (e.g. after the machine's IP changes)
  where                    print the data folder
"""
from __future__ import annotations

import argparse
import json
import sys

from sqlmodel import select

from . import security
from .config import Settings
from .credentials import save_token
from .db import session
from .models import AdminToken, AuditEvent, Device
from .tls import ensure_certs, local_ips


def _new_token(settings: Settings, label: str) -> str:
    tok = security.new_admin_token()
    with session(settings) as s:
        s.add(AdminToken(label=label, token_sha256=security.hash_token(tok)))
        s.add(AuditEvent(actor="cli", action="token.create", target=label))
        s.commit()
    return tok


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="jailbird", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", help="data folder (default: %%APPDATA%%\\Jailbird or ~/.local/share/jailbird)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    sv = sub.add_parser("serve")
    sv.add_argument("--no-legacy", action="store_true", help="don't open the plain-HTTP legacy listener")
    tk = sub.add_parser("token").add_subparsers(dest="tcmd", required=True)
    tc = tk.add_parser("create")
    tc.add_argument("label")
    tk.add_parser("list")
    tr = tk.add_parser("revoke")
    tr.add_argument("id")
    dv = sub.add_parser("device").add_subparsers(dest="dcmd", required=True)
    de = dv.add_parser("enroll")
    de.add_argument("name")
    de.add_argument("--udid")
    de.add_argument("--platform", default="ios", choices=["ios", "android"])
    dp = dv.add_parser("pair")
    dp.add_argument("--name")
    dp.add_argument("--ttl", type=int, default=15, help="minutes the code stays valid (default 15)")
    dl = dv.add_parser("list")
    dl.add_argument("selector", nargs="?", default="all")
    rp = sub.add_parser("repo").add_subparsers(dest="rcmd", required=True)
    rp.add_parser("status")
    rb = rp.add_parser("build")
    rb.add_argument("source")
    rb.add_argument("--scheme", action="append", choices=["rootful", "rootless", "roothide"])
    rb.add_argument("--publish", action="store_true")
    rb.add_argument("--dry-run", action="store_true")
    ra = rp.add_parser("add")
    ra.add_argument("file")
    ra.add_argument("--publish", action="store_true")
    rpub = rp.add_parser("publish")
    rpub.add_argument("files", nargs="*")
    rr = rp.add_parser("remove")
    rr.add_argument("package")
    rr.add_argument("--version")
    rr.add_argument("--arch")
    vt = sub.add_parser("vault").add_subparsers(dest="vcmd", required=True)
    vi = vt.add_parser("import")
    vi.add_argument("folder")
    vi.add_argument("--accept-unknown", action="store_true")
    vi.add_argument("--dry-run", action="store_true")
    vs = vt.add_parser("search")
    vs.add_argument("words", nargs="*")
    vt.add_parser("verify")
    vf = vt.add_parser("fetch")
    vf.add_argument("sha256")
    vf.add_argument("dest")
    dk = sub.add_parser("desktop")
    dk.add_argument("--port", type=int, default=8765)
    dk.add_argument("--no-browser", action="store_true")
    cr = sub.add_parser("cert").add_subparsers(dest="ccmd", required=True)
    cr.add_parser("regen")
    sub.add_parser("alerts")
    sc = sub.add_parser("schedules").add_subparsers(dest="scmd", required=True)
    sc.add_parser("list")
    sc.add_parser("defaults")
    ct = sub.add_parser("control").add_subparsers(dest="ccmd2", required=True)
    ct.add_parser("status")
    cs = ct.add_parser("stop")
    cs.add_argument("reason", nargs="*")
    ct.add_parser("resume")
    ca = ct.add_parser("autonomy")
    ca.add_argument("klass", nargs="?", choices=["destructive"])
    ca.add_argument("mode", nargs="?", choices=["allow", "dry_run_only"])
    sub.add_parser("backup")
    rs = sub.add_parser("restore")
    rs.add_argument("folder")
    lb = sub.add_parser("library").add_subparsers(dest="lcmd", required=True)
    li = lb.add_parser("index")
    li.add_argument("--full", action="store_true")
    lb.add_parser("status")
    osp = sub.add_parser("os").add_subparsers(dest="ocmd", required=True)
    od = osp.add_parser("day-one")
    od.add_argument("date", help="YYYY-MM-DD: day 1 of the day log")
    on = osp.add_parser("site-name")
    on.add_argument("name")
    op = osp.add_parser("person")
    op.add_argument("name")
    op.add_argument("--level", choices=["admin", "full", "simple"], default="full")
    op.add_argument("--pin", help="digits; asked for if left out (not for the simple level)")
    op.add_argument("--family", action="store_true")
    op.add_argument("--remove", action="store_true")
    osp.add_parser("people")
    sub.add_parser("where")
    a = p.parse_args(argv)

    settings = Settings.load(a.data)

    if a.cmd == "where":
        print(settings.data_dir)
    elif a.cmd == "init":
        settings.save()
        security.load_or_create_master_key(settings)
        ca, crt, _ = ensure_certs(settings)
        with session(settings) as s:
            has_token = s.exec(select(AdminToken).where(AdminToken.revoked == False)).first() is not None  # noqa: E712
        print(f"data folder : {settings.data_dir}")
        print(f"home CA     : {ca}")
        print(f"listeners   : https://<this machine>:{settings.https_port}  (all)")
        print(f"              http://<this machine>:{settings.http_port}   (legacy: check-in + APT repo only)")
        print(f"APT repo    : https://<this machine>:{settings.https_port}/repo/  (Cydia on iOS 2-9: http://...:{settings.http_port}/repo/)")
        print(f"addresses   : {', '.join(local_ips())}")
        if not has_token:
            tok = _new_token(settings, "owner")
            where = save_token(settings, tok)
            print(f"admin token : created and saved to {where} (used by the MCP server and CLI)")
        else:
            print("admin token : already exists")
    elif a.cmd == "serve":
        from .serve import run
        run(settings, http_legacy=not a.no_legacy)
    elif a.cmd == "token":
        if a.tcmd == "create":
            tok = _new_token(settings, a.label)
            print(tok)
            print("(shown once; store it somewhere safe)", file=sys.stderr)
        else:
            with session(settings) as s:
                if a.tcmd == "list":
                    for t in s.exec(select(AdminToken)):
                        print(f"{t.id}  {t.label:20} revoked={t.revoked} last_used={t.last_used}")
                else:
                    t = s.get(AdminToken, a.id)
                    if not t:
                        print("no such token", file=sys.stderr)
                        return 1
                    t.revoked = True
                    s.add(t)
                    s.add(AuditEvent(actor="cli", action="token.revoke", target=t.label))
                    s.commit()
                    print("revoked")
    elif a.cmd == "device":
        with session(settings) as s:
            if a.dcmd == "pair":
                from datetime import timedelta
                from . import pairing
                from .models import PairingCode, utcnow
                code = pairing.new_code()
                pc = PairingCode(code=pairing.normalize(code), name=a.name,
                                 expires_at=utcnow() + timedelta(minutes=a.ttl))
                s.add(pc)
                s.add(AuditEvent(actor="cli", action="pairing.create", target=pc.id, detail={"name": a.name}))
                s.commit()
                ips = [ip for ip in local_ips() if not ip.startswith("127.")]
                print(f"pairing code : {code}   (single use, {a.ttl} min)")
                print(f"on the device: ark enroll {ips[0] if ips else '<this machine>'} {code}")
            elif a.dcmd == "enroll":
                d = Device(name=a.name, udid=a.udid, platform=a.platform)
                s.add(d)
                s.add(AuditEvent(actor="cli", action="device.enroll", target=d.id, detail={"name": a.name}))
                s.commit()
                key = security.load_or_create_master_key(settings)
                print(json.dumps({"device_id": d.id, "secret": security.device_secret(key, d.id, d.key_version)}, indent=2))
            else:
                from .selectors import matches, parse
                terms = parse(a.selector)
                for d in s.exec(select(Device).order_by(Device.name)):
                    if matches(d, terms):
                        print(f"{d.id}  {d.name:24} {d.product_type or '-':12} iOS {d.os_version or '-':8} "
                              f"last_seen={d.last_seen} revoked={d.revoked}")
    elif a.cmd == "backup":
        from .arkos import backup
        from .db import get_engine
        get_engine(settings)
        out = backup.run(settings)
        with session(settings) as s:
            s.add(AuditEvent(actor="cli", action="backup.run", detail={"folder": out["folder"], "copied_to": out["copied_to"]}))
            s.commit()
        print(json.dumps(out, indent=2))
    elif a.cmd == "restore":
        from pathlib import Path
        from .arkos import backup
        print("Stop `jailbird serve` first. Restoring over a running server loses what it writes meanwhile.")
        print(json.dumps(backup.restore(settings, Path(a.folder)), indent=2))
    elif a.cmd == "library":
        from .arkos import library
        print(json.dumps(library.index(settings, full=a.full) if a.lcmd == "index" else library.status(settings), indent=2))
    elif a.cmd == "os":
        from .arkos import core as oscore, people as ospeople
        from .db import get_engine
        from .models import Person
        get_engine(settings)
        if a.ocmd in ("day-one", "site-name"):
            if a.ocmd == "day-one" and not oscore.parse_day(a.date):
                raise SystemExit("the date is YYYY-MM-DD")
            settings.arkos = {**(settings.arkos or {}), **({"day_one": a.date} if a.ocmd == "day-one" else {"site_name": a.name})}
            settings.save()
            with session(settings) as s:
                s.add(AuditEvent(actor="cli", action="arkos.settings", detail=dict(settings.arkos)))
                s.commit()
            print(json.dumps(settings.arkos, indent=2))
        elif a.ocmd == "people":
            with session(settings) as s:
                for person in s.exec(select(Person).order_by(Person.name)):
                    print(f"{person.name:24} {person.level:7} family={person.family} active={person.active} "
                          f"pin={'yes' if person.pin_hash else 'no'}")
        else:
            pin = a.pin
            if not a.remove and pin is None and a.level != "simple":
                import getpass
                pin = getpass.getpass(f"PIN for {a.name} ({'6+' if a.level == 'admin' else '4+'} digits): ")
            with session(settings) as s:
                try:
                    if a.remove:
                        person = ospeople.set_person(s, a.name, active=False)
                    else:
                        person = ospeople.set_person(s, a.name, a.level, pin, a.family or None, True)
                except ValueError as e:
                    raise SystemExit(str(e))
                s.add(AuditEvent(actor="cli", action="arkos.person.set", target=person.id,
                                 detail={"name": person.name, "level": person.level, "active": person.active}))
                s.commit()
                print(f"{'removed' if a.remove else 'saved'}: {person.name} ({person.level})")
    elif a.cmd == "schedules":
        from .models import Schedule
        defaults = [("alerts", 15), ("signing", 60), ("blobs", 1440), ("routes", 1440), ("tools", 720),
                    ("arkos", 1), ("backup", 1440), ("library", 360)]
        with session(settings) as s:
            have = {x.kind for x in s.exec(select(Schedule).where(Schedule.enabled == True))}  # noqa: E712
            if a.scmd == "defaults":
                for kind, every in defaults:
                    if kind not in have:
                        s.add(Schedule(kind=kind, every_minutes=every))
                        s.add(AuditEvent(actor="cli", action="schedule.add", detail={"kind": kind, "every_minutes": every}))
                        print(f"added {kind} every {every} min")
                    else:
                        print(f"kept  {kind} (already scheduled)")
                s.commit()
            else:
                for x in s.exec(select(Schedule).order_by(Schedule.created_at)):
                    print(f"{x.id[:8]} {x.kind:8} every {x.every_minutes:>5} min  enabled={x.enabled}  last={x.last_run}")
    elif a.cmd == "control":
        from . import control
        if a.ccmd2 == "autonomy":
            if a.klass and a.mode:
                settings.autonomy = {**settings.autonomy, a.klass: a.mode}
                settings.save()
                with session(settings) as s:
                    s.add(AuditEvent(actor="cli", action="control.autonomy", detail={a.klass: a.mode}))
                    s.commit()
            print(json.dumps(settings.autonomy, indent=2))
            return 0
        if a.ccmd2 == "stop":
            out = control.stop(settings, "cli", " ".join(a.reason))
        elif a.ccmd2 == "resume":
            out = control.resume(settings, "cli")
        else:
            out = control.status(settings)
        if a.ccmd2 != "status":
            with session(settings) as s:
                s.add(AuditEvent(actor="cli", action=f"control.{a.ccmd2}", detail={"reason": " ".join(getattr(a, "reason", []))}))
                s.commit()
        print(json.dumps(out, indent=2))
    elif a.cmd == "alerts":
        from . import alerts
        with session(settings) as s:
            out = alerts.evaluate(s, settings.alerts)
        if not out["alerts"]:
            print("no alerts")
        for x in out["alerts"]:
            print(f"{x['severity']:8} {x['name']:24} {x['rule']:16} {x['message']}")
    elif a.cmd == "vault":
        from . import vault
        try:
            if a.vcmd == "import":
                out = vault.import_folder(settings, a.folder, a.accept_unknown, a.dry_run)
                out = {"counts": out["counts"], "mismatch": out["mismatch"], "unknown": out["unknown"][:50]}
            elif a.vcmd == "search":
                out = vault.search(settings, " ".join(a.words))
            elif a.vcmd == "verify":
                out = vault.verify(settings)
            else:
                out = vault.fetch(settings, a.sha256, a.dest)
        except vault.VaultError as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
        print(json.dumps(out, indent=2))
    elif a.cmd == "desktop":
        from .desktop.server import run as run_desktop
        run_desktop(a.port, not a.no_browser)
    elif a.cmd == "repo":
        from pathlib import Path
        from .repo.service import BuildError, RepoService
        svc = RepoService(settings)
        try:
            if a.rcmd == "status":
                out = svc.summary()
            elif a.rcmd == "build":
                out = svc.build(a.source, a.scheme, a.publish, a.dry_run)
            elif a.rcmd == "add":
                out = svc.stage_upload(Path(a.file).read_bytes())
                if a.publish:
                    out = {"staged": out, **svc.publish([out["file"]])}
            elif a.rcmd == "publish":
                out = svc.publish(a.files or None)
            else:
                out = svc.remove(a.package, a.version, a.arch)
        except BuildError as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
        if a.rcmd != "status":
            with session(settings) as s:
                s.add(AuditEvent(actor="cli", action=f"repo.{a.rcmd}", target=getattr(a, "source", None)
                                 or getattr(a, "package", None) or getattr(a, "file", None), detail={}))
                s.commit()
        print(json.dumps(out, indent=2))
    elif a.cmd == "cert":
        ensure_certs(settings, regenerate_server=True)
        print("server certificate re-issued")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
