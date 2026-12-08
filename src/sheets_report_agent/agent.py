import logging
from pathlib import Path

from .analysis import analyze
from .report import build_report
from .senders import dispatch
from .sources import load_rows


def setup_logging(log_file):
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    log = logging.getLogger("agent")
    log.setLevel(logging.INFO)
    if not log.handlers:
        fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        for h in (logging.StreamHandler(), logging.FileHandler(log_file, encoding="utf-8")):
            h.setFormatter(fmt)
            log.addHandler(h)
    return log


def run_once(cfg, fetch=None, sleep=None):
    kw = {}
    if fetch:
        kw["fetch"] = fetch
    if sleep:
        kw["sleep"] = sleep
    rows, source = load_rows(cfg, **kw)
    result = analyze(rows, cfg.z_threshold, cfg.min_history)
    text = build_report(result, source)
    sent = dispatch(cfg, text, result["date"].isoformat())
    return {"report": text, "anomalies": len(result["anomalies"]), "sent": sent, "source": source}
