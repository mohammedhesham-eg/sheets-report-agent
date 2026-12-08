import logging
import time
from datetime import datetime, timedelta

log = logging.getLogger("agent")


def seconds_until(hhmm, now=None):
    now = now or datetime.now()
    h, m = map(int, hhmm.split(":"))
    target = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return (target - now).total_seconds()


def run_forever(job, hhmm, sleep=time.sleep, max_runs=None):
    """يشغل job يوميًا في الوقت المحدد. أي خطأ في job يتسجل ولا يوقف الجدولة."""
    runs = 0
    while max_runs is None or runs < max_runs:
        wait = seconds_until(hhmm)
        log.info("التشغيل القادم بعد %d ثانية (الساعة %s)", wait, hhmm)
        sleep(wait)
        try:
            job()
        except Exception:  # noqa: BLE001
            log.exception("فشل التشغيل المجدول")
        runs += 1
