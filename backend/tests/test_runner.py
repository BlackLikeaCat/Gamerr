from app.runner import _parse_args


def test_runner_parses_tray_flag(monkeypatch) -> None:
    monkeypatch.setattr("sys.argv", ["gamerr", "--tray", "--no-browser"])

    args = _parse_args()

    assert args.tray is True
    assert args.no_browser is True


def test_runner_parses_init_runtime_flag(monkeypatch) -> None:
    monkeypatch.setattr("sys.argv", ["gamerr", "--init-runtime"])

    args = _parse_args()

    assert args.init_runtime is True
    assert args.tray is False
