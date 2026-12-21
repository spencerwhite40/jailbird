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
