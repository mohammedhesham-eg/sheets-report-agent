"""مصادر البيانات: Google Sheets (شيت منشور/مشارك بالرابط، تصدير CSV بدون مفاتيح) ثم CSV محلي كبديل."""
import csv
import io
import logging
import urllib.request
from datetime import date

from .retry import with_retry

log = logging.getLogger("agent")
REQUIRED = ("date", "metric", "value")


def parse_csv(text):
    """يحول نص CSV إلى قائمة صفوف {date, metric, value}. الصفوف التالفة تتسجل وتتخطى."""
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if not reader.fieldnames or not all(c in [f.strip().lower() for f in reader.fieldnames] for c in REQUIRED):
        raise ValueError("الأعمدة المطلوبة: date,metric,value")
    rows, bad = [], 0
    for i, raw in enumerate(reader, start=2):
        r = {k.strip().lower(): (v or "").strip() for k, v in raw.items() if k}
        try:
            rows.append({
                "date": date.fromisoformat(r["date"]),
                "metric": r["metric"],
                "value": float(r["value"].replace(",", "")),
            })
        except (ValueError, KeyError):
            bad += 1
            log.warning("صف رقم %d تالف وتم تخطيه: %s", i, raw)
    if not rows:
        raise ValueError("لا توجد صفوف صالحة")
    if bad:
        log.warning("تم تخطي %d صف تالف", bad)
    return rows


def fetch_sheet_text(sheet_id, gid="0", timeout=15):
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
    req = urllib.request.Request(url, headers={"User-Agent": "sheets-report-agent/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def load_rows(cfg, fetch=fetch_sheet_text, sleep=None):
    """يرجع (rows, source_label). يحاول الشيت بإعادة محاولة، ولو فشل يستخدم CSV المحلي."""
    kw = {} if sleep is None else {"sleep": sleep}
    if cfg.sheet_id:
        try:
            text = with_retry(lambda: fetch(cfg.sheet_id, cfg.sheet_gid), cfg.retries, cfg.backoff,
                              what="قراءة Google Sheets", **kw)
            return parse_csv(text), "Google Sheets"
        except Exception as exc:  # noqa: BLE001
            log.error("تعذر قراءة الشيت (%s)، سيتم استخدام الملف المحلي", exc)
    else:
        log.info("SHEET_ID غير مضبوط، استخدام الملف المحلي")
    with open(cfg.csv_fallback, encoding="utf-8") as f:
        return parse_csv(f.read()), f"ملف محلي ({cfg.csv_fallback})"
