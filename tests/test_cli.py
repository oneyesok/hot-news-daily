"""通过真实 run.py 入口测试预览与常规发送。"""

import runpy
import sys
from pathlib import Path
from unittest.mock import Mock

from hot_news_daily import main

ENTRY_POINT = Path(__file__).resolve().parents[1] / "run.py"


def mock_fetchers(monkeypatch):
    for fetcher in ("fetch_ithome", "fetch_36kr", "fetch_juejin", "fetch_baidu"):
        monkeypatch.setattr(main, fetcher, lambda name=fetcher: [f"• {name} 样本标题"])


def test_dry_run_does_not_require_smtp_or_send(monkeypatch, capsys):
    mock_fetchers(monkeypatch)
    for key in ("SENDER_EMAIL", "SMTP_PASSWORD", "RECEIVER_EMAIL"):
        monkeypatch.delenv(key, raising=False)
    send = Mock()
    monkeypatch.setattr(main, "send_email", send)
    monkeypatch.setattr(sys, "argv", ["run.py", "--dry-run"])

    runpy.run_path(str(ENTRY_POINT), run_name="__main__")

    report = capsys.readouterr().out
    for label in ("IT之家", "36氪", "掘金热门", "百度热搜"):
        assert label in report
    assert report.count("样本标题") == 4
    send.assert_not_called()


def test_default_run_passes_report_to_sender(monkeypatch, capsys):
    mock_fetchers(monkeypatch)
    monkeypatch.setenv("SENDER_EMAIL", "test-sender@example.invalid")
    monkeypatch.setenv("SMTP_PASSWORD", "fake-credential")
    monkeypatch.setenv("RECEIVER_EMAIL", "test-recipient@example.invalid")
    send = Mock()
    monkeypatch.setattr(main, "send_email", send)
    monkeypatch.setattr(sys, "argv", ["run.py"])

    runpy.run_path(str(ENTRY_POINT), run_name="__main__")

    send.assert_called_once()
    smtp, report = send.call_args.args
    assert smtp.receiver_email == "test-recipient@example.invalid"
    assert report in capsys.readouterr().out
    assert report.count("样本标题") == 4
