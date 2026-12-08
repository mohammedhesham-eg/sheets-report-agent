import os
import sys
import tempfile
import unittest
from datetime import date, datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from sheets_report_agent.analysis import analyze, modified_z  # noqa: E402
from sheets_report_agent.agent import run_once  # noqa: E402
from sheets_report_agent.config import Config  # noqa: E402
from sheets_report_agent.report import build_report  # noqa: E402
from sheets_report_agent.retry import with_retry  # noqa: E402
from sheets_report_agent.scheduler import seconds_until  # noqa: E402
from sheets_report_agent.senders import dispatch, send_email, send_telegram  # noqa: E402
from sheets_report_agent.sources import load_rows, parse_csv  # noqa: E402

SAMPLE = os.path.join(os.path.dirname(__file__), "..", "data", "sample.csv")
NOSLEEP = lambda s: None  # noqa: E731


def cfg(**kw):
    c = Config(csv_fallback=SAMPLE, output_dir=tempfile.mkdtemp(), backoff=0, **kw)
    return c


class Parse(unittest.TestCase):
    def test_skips_bad_rows(self):
        rows = parse_csv("date,metric,value\n2026-01-01,a,1\n2026-01-02,a,xx\n")
        self.assertEqual(len(rows), 1)

    def test_missing_columns(self):
        with self.assertRaises(ValueError):
            parse_csv("a,b\n1,2\n")

    def test_thousands_separator(self):
        self.assertEqual(parse_csv('date,metric,value\n2026-01-01,a,"1,500"\n')[0]["value"], 1500)


class Analysis(unittest.TestCase):
    def test_detects_anomaly(self):
        rows = [{"date": date(2026, 1, i), "metric": "m", "value": 100 + i % 3} for i in range(1, 11)]
        rows.append({"date": date(2026, 1, 11), "metric": "m", "value": 500})
        self.assertEqual(len(analyze(rows)["anomalies"]), 1)

    def test_normal_no_anomaly(self):
        rows = [{"date": date(2026, 1, i), "metric": "m", "value": 100 + i % 3} for i in range(1, 12)]
        self.assertEqual(analyze(rows)["anomalies"], [])

    def test_short_history_no_flag(self):
        rows = [{"date": date(2026, 1, i), "metric": "m", "value": v} for i, v in enumerate([1, 1, 900], 1)]
        self.assertEqual(analyze(rows)["anomalies"], [])

    def test_zero_mad(self):
        self.assertEqual(modified_z(100, [100] * 6), 0.0)
        self.assertEqual(modified_z(300, [100] * 6), float("inf"))

    def test_sample_flags_sales_and_refunds(self):
        rows, _ = load_rows(cfg())
        names = {a["metric"] for a in analyze(rows)["anomalies"]}
        self.assertEqual(names, {"المبيعات", "المرتجعات"})


class Retry(unittest.TestCase):
    def test_succeeds_after_failures(self):
        n = {"i": 0}

        def f():
            n["i"] += 1
            if n["i"] < 3:
                raise IOError("x")
            return "ok"
        self.assertEqual(with_retry(f, 3, 0, sleep=NOSLEEP), "ok")

    def test_raises_after_all(self):
        with self.assertRaises(IOError):
            with_retry(lambda: (_ for _ in ()).throw(IOError("x")), 2, 0, sleep=NOSLEEP)


class Sources(unittest.TestCase):
    def test_fallback_when_sheet_down(self):
        c = cfg(sheet_id="abc")

        def boom(*a):
            raise IOError("offline")
        rows, label = load_rows(c, fetch=boom, sleep=NOSLEEP)
        self.assertIn("ملف محلي", label)
        self.assertTrue(rows)

    def test_uses_sheet_when_ok(self):
        c = cfg(sheet_id="abc")
        _, label = load_rows(c, fetch=lambda *a: "date,metric,value\n2026-01-01,a,1\n")
        self.assertEqual(label, "Google Sheets")

    def test_bad_sheet_content_falls_back(self):
        c = cfg(sheet_id="abc")
        _, label = load_rows(c, fetch=lambda *a: "<html>login</html>", sleep=NOSLEEP)
        self.assertIn("ملف محلي", label)


class Senders(unittest.TestCase):
    def test_telegram_requires_config(self):
        with self.assertRaises(RuntimeError):
            send_telegram(cfg(), "x", "d")

    def test_telegram_retries(self):
        c = cfg(telegram_token="t", telegram_chat_id="1", retries=3)
        calls = []

        def post(*a):
            calls.append(1)
            if len(calls) < 3:
                raise IOError("net")
        send_telegram(c, "x", "d", post=post, sleep=NOSLEEP)
        self.assertEqual(len(calls), 3)

    def test_email_sent(self):
        c = cfg(smtp_host="h", mail_to="a@b.c")
        got = []
        send_email(c, "نص", "d", smtp=lambda cf, m: got.append(m), sleep=NOSLEEP)
        self.assertEqual(got[0]["To"], "a@b.c")

    def test_one_channel_failure_does_not_stop_others(self):
        c = cfg(channels=["telegram", "file"])
        res = dispatch(c, "x", "2026-01-01")
        self.assertTrue(res["telegram"].startswith("فشل"))
        self.assertEqual(res["file"], "ok")


class EndToEnd(unittest.TestCase):
    def test_full_run_offline(self):
        c = cfg(channels=["file"], sheet_id="abc", retries=2)

        def boom(*a):
            raise IOError("offline")
        out = run_once(c, fetch=boom, sleep=NOSLEEP)
        self.assertEqual(out["anomalies"], 2)
        self.assertIn("أرقام شاذة", out["report"])
        self.assertTrue(os.path.exists(os.path.join(c.output_dir, "report-2026-12-04.txt")))

    def test_report_no_anomaly_text(self):
        r = build_report({"date": date(2026, 1, 1), "metrics": [], "anomalies": []}, "s")
        self.assertIn("لا توجد أرقام شاذة", r)


class Scheduler(unittest.TestCase):
    def test_next_day_if_passed(self):
        self.assertEqual(seconds_until("08:00", datetime(2026, 1, 1, 9, 0)), 23 * 3600)

    def test_same_day(self):
        self.assertEqual(seconds_until("08:00", datetime(2026, 1, 1, 7, 0)), 3600)


if __name__ == "__main__":
    unittest.main()
