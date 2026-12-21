from jailbird_server.cli import main


def test_schedule_defaults_and_control(settings, capsys, monkeypatch):
    monkeypatch.setenv("JAILBIRD_DATA", str(settings.data_dir))
    main(["--data", str(settings.data_dir), "init"])
    main(["--data", str(settings.data_dir), "schedules", "defaults"])
    out = capsys.readouterr().out
    assert "added alerts every 15 min" in out and "added routes every 1440 min" in out
    main(["--data", str(settings.data_dir), "schedules", "defaults"])
    assert "kept  alerts" in capsys.readouterr().out
    main(["--data", str(settings.data_dir), "control", "stop", "test", "reason"])
    assert '"stopped": true' in capsys.readouterr().out
    main(["--data", str(settings.data_dir), "control", "resume"])
    assert '"stopped": false' in capsys.readouterr().out


def test_autonomy_dry_run_only(settings, capsys):
    from fastapi.testclient import TestClient
    from jailbird_server.app import create_app
    from jailbird_server.cli import _new_token
    from jailbird_server.config import Settings
    d = str(settings.data_dir)
    main(["--data", d, "init"])
    main(["--data", d, "control", "autonomy", "destructive", "dry_run_only"])
    assert '"destructive": "dry_run_only"' in capsys.readouterr().out
    s = Settings.load(settings.data_dir)
    c = TestClient(create_app(s, "https"), client=("192.168.1.70", 1))
    h = {"Authorization": f"Bearer {_new_token(s, 't')}"}
    c.post("/v1/admin/hosts", headers=h, json={"name": "pc", "address": "127.0.0.1", "user": "u"})
    assert c.post("/v1/admin/hosts/pc/exec", headers=h, json={"command": "echo"}).status_code == 403
    assert c.post("/v1/admin/hosts/pc/exec", headers=h, json={"command": "echo", "dry_run": True}).status_code == 200
    assert c.post("/v1/admin/ssh/group", headers=h, json={"select": "all", "command": "x", "dry_run": False}).status_code == 403
    assert c.get("/v1/admin/control", headers=h).json()["autonomy"] == {"destructive": "dry_run_only"}
    main(["--data", d, "control", "autonomy", "destructive", "allow"])
    assert c.post("/v1/admin/ssh/group", headers=h, json={"select": "all", "command": "x", "dry_run": False}).status_code == 200
