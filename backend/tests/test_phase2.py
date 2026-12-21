"""Phase 2 acceptance tests: .deb format, the three package schemes, one-source theme packaging,
the APT repo index, the admin API + /repo/ serving on both listeners, and the repo/theme MCP tools.
Where dpkg-deb / dpkg-scanpackages / apt-get exist (Linux CI), the output is checked against the real tools."""
import bz2
import gzip
import hashlib
import io
import json
import lzma
import shutil
import subprocess
import tarfile

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from jailbird_server import security
from jailbird_server.app import create_app
from jailbird_server.cli import _new_token
from jailbird_server.repo.deb import DebFile, DebSpec, build, parse_control, read_control
from jailbird_server.repo.index import Repo, RepoError
from jailbird_server.repo.package import build_package
from jailbird_server.repo.schemes import ROOTFUL, ROOTHIDE, ROOTLESS
from jailbird_server.repo.theme import ThemeError, build_theme

LAN = ("192.168.1.50", 50000)
needs = lambda tool: pytest.mark.skipif(shutil.which(tool) is None, reason=f"{tool} not installed")  # noqa: E731


def members(deb: bytes) -> dict[str, bytes]:
    pos, out = 8, {}
    while pos + 60 <= len(deb):
        h = deb[pos:pos + 60]
        size = int(h[48:58])
        out[h[:16].decode().strip()] = deb[pos + 60:pos + 60 + size]
        pos += 60 + size + size % 2
    return out


def data_paths(deb: bytes) -> dict[str, int]:
    with tarfile.open(fileobj=io.BytesIO(members(deb)["data.tar.gz"])) as t:
        return {m.name: m.mode for m in t.getmembers()}


@pytest.fixture
def theme_src(tmp_path):
    root = tmp_path / "MyTheme"
    (root / "icons").mkdir(parents=True)
    for bid, col in (("com.apple.mobilesafari", (0, 100, 255)), ("com.apple.Preferences", (128, 128, 128))):
        Image.new("RGBA", (512, 512), col + (255,)).save(root / "icons" / f"{bid}.png")
    Image.new("RGB", (400, 800), (10, 10, 30)).save(root / "wallpaper.png")
    (root / "theme.json").write_text(json.dumps({"id": "com.example.mytheme", "name": "My Theme", "version": "1.2.0",
                                                 "author": "Tester"}))
    return root


@pytest.fixture
def pkg_src(tmp_path):
    root = tmp_path / "hello"
    (root / "layout" / "usr" / "bin").mkdir(parents=True)
    (root / "layout" / "usr" / "bin" / "jb-hello").write_text("#!/bin/sh\necho hello\n")
    (root / "layout" / "Library" / "Jailbird").mkdir(parents=True)
    (root / "layout" / "Library" / "Jailbird" / "hello.txt").write_text("hi\n")
    (root / "scripts").mkdir()
    (root / "scripts" / "postinst").write_text("#!/bin/sh\nexit 0\n")
    (root / "package.json").write_text(json.dumps({"Package": "com.example.hello", "Name": "Hello", "Version": "0.1",
                                                   "Description": "test\n\nsecond paragraph", "Section": "Utilities",
                                                   "Depends": "firmware (>= 2.0)",
                                                   "depends_by_scheme": {"rootless": "firmware (>= 15.0)"}}))
    return root


# ---------------- .deb format ----------------
def test_deb_layout_and_roundtrip():
    deb = build(DebSpec({"Package": "a.b", "Version": "1", "Architecture": "iphoneos-arm", "Description": "x\ny"},
                        [DebFile("/Library/a/b.txt", b"hi")]))
    assert deb.startswith(b"!<arch>\n")
    assert list(members(deb)) == ["debian-binary", "control.tar.gz", "data.tar.gz"]
    assert members(deb)["debian-binary"] == b"2.0\n"
    ctl = read_control(deb)
    assert ctl["Package"] == "a.b" and ctl["Installed-Size"] == "1" and ctl["Description"] == "x\ny"
    paths = data_paths(deb)
    assert set(paths) == {".", "./Library", "./Library/a", "./Library/a/b.txt"}   # parents listed explicitly
    # reproducible
    assert deb == build(DebSpec({"Package": "a.b", "Version": "1", "Architecture": "iphoneos-arm",
                                 "Description": "x\ny"}, [DebFile("/Library/a/b.txt", b"hi")]))
    with pytest.raises(ValueError):
        build(DebSpec({"Package": "a.b", "Version": "1"}))
    assert parse_control("A: 1\nB: x\n y\n .\n z\n") == {"A": "1", "B": "x\ny\n.\nz"}


def test_scheme_paths():
    assert ROOTFUL.path("/Library/Themes") == "/Library/Themes" and ROOTFUL.arch == "iphoneos-arm"
    assert ROOTLESS.path("Library/Themes") == "/var/jb/Library/Themes" and ROOTLESS.arch == "iphoneos-arm64"
    assert ROOTHIDE.path("/Library/Themes") == "/Library/Themes" and ROOTHIDE.arch == "iphoneos-arm64e"


# ---------------- themes: one source, every engine and scheme ----------------
def test_theme_build_every_scheme(theme_src):
    debs = build_theme(theme_src)
    assert set(debs) == {"rootful", "rootless", "roothide"}
    rf, rl, rh = (read_control(debs[k]) for k in ("rootful", "rootless", "roothide"))
    assert (rf["Architecture"], rl["Architecture"], rh["Architecture"]) == ("iphoneos-arm", "iphoneos-arm64", "iphoneos-arm64e")
    assert rf["Depends"] == "winterboard | com.spark.snowboard"
    assert rl["Depends"] == rh["Depends"] == "com.spark.snowboard"
    assert rf["Package"] == rl["Package"] == rh["Package"] == "com.example.mytheme" and rf["Section"] == "Themes"
    p = data_paths(debs["rootful"])
    base = "./Library/Themes/My Theme.theme"
    for f in ("Info.plist", "Icons/com.apple.mobilesafari.png", "Icons/com.apple.mobilesafari@2x.png",
              "IconBundles/com.apple.mobilesafari-large.png", "IconBundles/com.apple.mobilesafari-large@3x.png",
              "Wallpaper.png", "Wallpaper@2x.png"):
        assert f"{base}/{f}" in p, f
    rl_paths = data_paths(debs["rootless"])
    assert all(x.startswith("./var/jb") or x in (".", "./var") for x in rl_paths)
    assert not any("/Icons/" in x for x in rl_paths)          # WinterBoard doesn't exist rootless
    assert f"./var/jb/Library/Themes/My Theme.theme/IconBundles/com.apple.Preferences-large@2x.png" in rl_paths
    with tarfile.open(fileobj=io.BytesIO(members(debs["rootful"])["data.tar.gz"])) as t:
        icon = t.extractfile(f"{base}/IconBundles/com.apple.mobilesafari-large@3x.png").read()
    assert Image.open(io.BytesIO(icon)).size == (180, 180)
    assert build_theme(theme_src) == debs  # deterministic


def test_palette_colors_shrinks(theme_src):
    full = build_theme(theme_src)["rootful"]
    meta = json.loads((theme_src / "theme.json").read_text())
    (theme_src / "theme.json").write_text(json.dumps({**meta, "palette_colors": 16}))
    pal = build_theme(theme_src)["rootful"]
    with tarfile.open(fileobj=io.BytesIO(members(pal)["data.tar.gz"])) as t:
        icon = Image.open(io.BytesIO(t.extractfile("./Library/Themes/My Theme.theme/Icons/com.apple.mobilesafari@2x.png").read()))
    assert icon.mode == "P" and icon.size == (114, 114) and len(pal) <= len(full)
    (theme_src / "theme.json").write_text(json.dumps({**meta, "palette_colors": 999}))
    with pytest.raises(ThemeError):
        build_theme(theme_src)


def test_theme_validation(theme_src):
    (theme_src / "icons" / "bad name!.png").write_bytes(b"x")
    with pytest.raises(ThemeError):
        build_theme(theme_src)


def test_generic_package(pkg_src):
    debs = build_package(pkg_src)
    rl = data_paths(debs["rootless"])
    assert rl["./var/jb/usr/bin/jb-hello"] == 0o755 and rl["./var/jb/Library/Jailbird/hello.txt"] == 0o644
    assert "./usr/bin/jb-hello" in data_paths(debs["rootful"])
    assert read_control(debs["rootless"])["Depends"] == "firmware (>= 15.0)"
    assert read_control(debs["rootful"])["Depends"] == "firmware (>= 2.0)"
    with tarfile.open(fileobj=io.BytesIO(members(debs["rootful"])["control.tar.gz"])) as t:
        assert t.getmember("./postinst").mode == 0o755


# ---------------- repo index ----------------
def test_repo_index(tmp_path, theme_src):
    repo = Repo(tmp_path / "repo").ensure()
    for d in build_theme(theme_src).values():
        assert repo.add(d)["status"] == "added"
    again = build_theme(theme_src)["rootful"]
    assert repo.add(again)["status"] == "unchanged"
    changed = theme_src / "theme.json"
    changed.write_text(changed.read_text().replace("Tester", "Someone else"))
    with pytest.raises(RepoError):
        repo.add(build_theme(theme_src)["rootful"])           # same version, different content
    release = (tmp_path / "repo" / "Release").read_text()
    assert "Architectures: iphoneos-arm iphoneos-arm64 iphoneos-arm64e" in release
    plain = (tmp_path / "repo" / "Packages").read_bytes()
    assert gzip.decompress((tmp_path / "repo" / "Packages.gz").read_bytes()) == plain
    assert bz2.decompress((tmp_path / "repo" / "Packages.bz2").read_bytes()) == plain
    assert lzma.decompress((tmp_path / "repo" / "Packages.xz").read_bytes()) == plain
    for name in ("Packages", "Packages.gz", "Packages.bz2", "Packages.xz"):
        data = (tmp_path / "repo" / name).read_bytes()
        assert f" {hashlib.sha256(data).hexdigest()} {len(data):>16} {name}" in release
    stanzas = [parse_control(s) for s in plain.decode().strip().split("\n\n")]
    assert len(stanzas) == 3
    for st in stanzas:
        assert hashlib.sha256((tmp_path / "repo" / st["Filename"]).read_bytes()).hexdigest() == st["SHA256"]
    assert repo.remove("com.example.mytheme", arch="iphoneos-arm64") and len(repo.packages()) == 2


@needs("dpkg-deb")
def test_real_dpkg_accepts_every_scheme(tmp_path, theme_src, pkg_src):
    for src, builder in ((theme_src, build_theme), (pkg_src, build_package)):
        for scheme, deb in builder(src).items():
            f = tmp_path / f"{src.name}-{scheme}.deb"
            f.write_bytes(deb)
            info = subprocess.run(["dpkg-deb", "-f", str(f), "Package", "Architecture"], capture_output=True, text=True,
                                  check=True).stdout
            assert "Architecture: iphoneos-arm" in info
            subprocess.run(["dpkg-deb", "-c", str(f)], capture_output=True, check=True)
            out = tmp_path / f"x-{src.name}-{scheme}"
            subprocess.run(["dpkg-deb", "-x", str(f), str(out)], check=True)
            assert (out / "var/jb").exists() == (scheme == "rootless")


@needs("apt-get")
def test_real_apt_resolves_each_scheme(tmp_path, theme_src):
    repo = Repo(tmp_path / "repo").ensure()
    for d in build_theme(theme_src).values():
        repo.add(d)
    apt = tmp_path / "apt"
    for sub in ("lists/partial", "cache/archives/partial", "etc/preferences.d", "etc/sources.list.d", "state"):
        (apt / sub).mkdir(parents=True)
    (apt / "state" / "status").write_text("")
    (apt / "etc" / "sources.list").write_text(f"deb [trusted=yes] file:{tmp_path / 'repo'}/ ./\n")
    for arch in ("iphoneos-arm", "iphoneos-arm64", "iphoneos-arm64e"):
        o = [f"-oDir::Etc={apt / 'etc'}", f"-oDir::State::Lists={apt / 'lists'}", f"-oDir::Cache={apt / 'cache'}",
             f"-oDir::State::status={apt / 'state' / 'status'}", f"-oAPT::Architecture={arch}",
             f"-oAPT::Architectures={arch}", "-oDebug::NoLocking=1"]
        subprocess.run(["apt-get", *o, "update"], capture_output=True, check=True)
        show = subprocess.run(["apt-cache", *o, "show", "com.example.mytheme"], capture_output=True, text=True,
                              check=True).stdout
        assert f"Architecture: {arch}\n" in show and show.count("Package:") == 1


# ---------------- API, serving, MCP ----------------
@pytest.fixture
def token(settings):
    security.load_or_create_master_key(settings)
    return _new_token(settings, "test")


def test_repo_api_and_serving(settings, token, theme_src, pkg_src):
    c = TestClient(create_app(settings, "https"), client=LAN)
    legacy = TestClient(create_app(settings, "http-legacy"), client=LAN)
    h = {"Authorization": f"Bearer {token}"}
    assert c.post("/v1/admin/repo/build", json={"source": str(theme_src)}).status_code == 401
    dry = c.post("/v1/admin/repo/build", json={"source": str(theme_src), "dry_run": True}, headers=h).json()
    assert dry["kind"] == "theme" and len(dry["built"]) == 3 and c.get("/v1/admin/repo", headers=h).json()["staged"] == []
    assert c.post("/v1/admin/repo/build", json={"source": str(pkg_src), "kind": "theme"}, headers=h).status_code == 400
    b = c.post("/v1/admin/repo/build", json={"source": str(theme_src)}, headers=h).json()
    assert len(c.get("/v1/admin/repo", headers=h).json()["staged"]) == 3
    pub = c.post("/v1/admin/repo/publish", json={}, headers=h).json()
    assert len(pub["published"]) == 3 and not pub["errors"]
    up = c.post("/v1/admin/repo/upload", content=build_package(pkg_src, ["rootful"])["rootful"], headers=h).json()
    assert up["Architecture"] == "iphoneos-arm"
    c.post("/v1/admin/repo/publish", json={"files": [up["file"]]}, headers=h)
    summary = c.get("/v1/admin/repo", headers=h).json()
    assert len(summary["packages"]) == 4 and summary["staged"] == []
    # served on both listeners, gzip/bz2 index and the .deb itself
    for cl in (c, legacy):
        rel = cl.get("/repo/Release")
        assert rel.status_code == 200 and "iphoneos-arm64e" in rel.text
        pk = cl.get("/repo/Packages.bz2")
        assert pk.status_code == 200 and b"com.example.hello" in bz2.decompress(pk.content)
        fn = summary["packages"][0]["Filename"]
        deb = cl.get(f"/repo/{fn}")
        assert deb.status_code == 200 and deb.headers["content-type"] == "application/vnd.debian.binary-package"
        assert hashlib.sha256(deb.content).hexdigest() == summary["packages"][0]["SHA256"]
        assert cl.get("/repo/../jailbird.db").status_code == 404
        assert cl.get("/repo/%2e%2e/master.key").status_code == 404
    assert legacy.get("/v1/admin/repo", headers=h).status_code == 404
    assert TestClient(create_app(settings, "http-legacy"), client=("8.8.8.8", 1)).get("/repo/Release").status_code == 403
    rm = c.post("/v1/admin/repo/remove", json={"package": "com.example.hello"}, headers=h).json()
    assert rm["removed"] and (settings.data_dir / "trash").exists()
    assert "com.example.hello" not in c.get("/repo/Packages").text
    actions = [e["action"] for e in c.get("/v1/admin/audit", headers=h).json()]
    assert {"theme.build", "repo.publish", "repo.upload", "repo.remove"} <= set(actions)
    themes = c.get("/v1/admin/themes", headers=h).json()
    assert themes["themes"] == []                              # default root is <data>/themes, empty here
    settings.theme_dirs = [str(theme_src.parent)]
    t2 = TestClient(create_app(settings, "https"), client=LAN).get("/v1/admin/themes", headers=h).json()["themes"]
    assert t2[0]["id"] == "com.example.mytheme" and t2[0]["published"] == ["iphoneos-arm", "iphoneos-arm64", "iphoneos-arm64e"]
    assert b["built"][0]["SHA256"]


def test_mcp_repo_tools(settings, token, theme_src, pkg_src, tmp_path):
    import asyncio
    from jailbird_server import mcp_server
    c = TestClient(create_app(settings, "https"), client=("127.0.0.1", 1))
    c.headers["Authorization"] = f"Bearer {token}"
    mcp_server.backend._client = c
    tools = {t.name: t for t in asyncio.run(mcp_server.mcp.list_tools())}
    for n in ("repo_list", "repo_build", "repo_upload", "repo_publish", "repo_remove", "theme_list", "theme_build"):
        assert n in tools
    assert tools["repo_list"].annotations.read_only_hint and tools["repo_remove"].annotations.destructive_hint
    assert not tools["repo_build"].annotations.read_only_hint
    out = mcp_server.theme_build(str(theme_src), schemes=["rootless"], publish=True)
    assert out["published"]["published"][0]["Architecture"] == "iphoneos-arm64"
    with pytest.raises(RuntimeError):
        mcp_server.theme_build(str(pkg_src))
    f = tmp_path / "hello.deb"
    f.write_bytes(build_package(pkg_src, ["roothide"])["roothide"])
    assert mcp_server.repo_upload(str(f), publish=True)["published"][0]["status"] == "added"
    assert len(mcp_server.repo_list()["packages"]) == 2
    assert mcp_server.repo_remove("com.example.hello", dry_run=True)["would_remove"]
    assert len(mcp_server.repo_list()["packages"]) == 2
