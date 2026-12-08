import argparse
import sys

from .agent import run_once, setup_logging
from .config import Config, load_dotenv
from .scheduler import run_forever


def main(argv=None):
    p = argparse.ArgumentParser(prog="sheets_report_agent", description="وكيل تقارير من Google Sheets")
    p.add_argument("--once", action="store_true", help="تشغيل مرة واحدة والخروج")
    p.add_argument("--schedule", action="store_true", help="تشغيل يومي مجدول (SCHEDULE_TIME)")
    p.add_argument("--csv", help="استخدام ملف CSV محلي بدل الشيت")
    a = p.parse_args(argv)
    load_dotenv()
    cfg = Config.from_env()
    if a.csv:
        cfg.sheet_id, cfg.csv_fallback = "", a.csv
    setup_logging(cfg.log_file)
    if a.schedule:
        run_forever(lambda: run_once(cfg), cfg.schedule_time)
        return 0
    out = run_once(cfg)
    print(out["report"])
    print("\nالإرسال:", out["sent"])
    return 0 if all(v == "ok" for v in out["sent"].values()) else 2


if __name__ == "__main__":
    sys.exit(main())
