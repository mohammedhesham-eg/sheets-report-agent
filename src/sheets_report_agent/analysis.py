"""تلخيص وكشف الشذوذ. الكشف بـ modified z-score (MAD) لأنه مقاوم للقيم المتطرفة نفسها."""
import statistics
from collections import defaultdict


def modified_z(value, history):
    med = statistics.median(history)
    mad = statistics.median(abs(x - med) for x in history)
    if mad == 0:
        # لا تشتت في التاريخ: أي اختلاف ملحوظ عن الوسيط يعتبر شاذ
        if value == med:
            return 0.0
        return float("inf") if abs(value - med) > 0.05 * (abs(med) or 1) else 0.0
    return 0.6745 * (value - med) / mad


def analyze(rows, z_threshold=3.5, min_history=5):
    by_metric = defaultdict(list)
    for r in rows:
        by_metric[r["metric"]].append(r)
    latest_day = max(r["date"] for r in rows)
    metrics, anomalies = [], []
    for name, items in sorted(by_metric.items()):
        items.sort(key=lambda r: r["date"])
        today = [r for r in items if r["date"] == latest_day]
        if not today:
            continue
        value = sum(r["value"] for r in today)
        history = [r["value"] for r in items if r["date"] < latest_day]
        prev = history[-1] if history else None
        change = ((value - prev) / prev * 100) if prev not in (None, 0) else None
        avg = statistics.mean(history) if history else None
        entry = {"metric": name, "value": value, "previous": prev, "change_pct": change,
                 "average": avg, "z": None, "anomaly": False}
        if len(history) >= min_history:
            z = modified_z(value, history)
            entry["z"] = z
            if abs(z) >= z_threshold:
                entry["anomaly"] = True
                anomalies.append(entry)
        metrics.append(entry)
    return {"date": latest_day, "metrics": metrics, "anomalies": anomalies}
