import logging
import time

log = logging.getLogger("agent")


def with_retry(fn, retries=3, backoff=1.0, sleep=time.sleep, what="operation"):
    """ينفذ fn وإذا فشلت يعيد المحاولة بتأخير متضاعف. بعد آخر محاولة يرفع الاستثناء."""
    last = None
    for attempt in range(1, retries + 1):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last = exc
            log.warning("%s فشلت (محاولة %d/%d): %s", what, attempt, retries, exc)
            if attempt < retries:
                sleep(backoff * (2 ** (attempt - 1)))
    raise last
