"""صياغة الملخص اليومي بالعربي."""
AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def num(x, digits=1):
    s = f"{x:,.{digits}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def build_report(result, source):
    d = result["date"].isoformat()
    lines = [f"📊 ملخص يوم {d}", f"المصدر: {source}", ""]
    for m in result["metrics"]:
        line = f"• {m['metric']}: {num(m['value'])}"
        if m["change_pct"] is not None:
            arrow = "⬆️" if m["change_pct"] > 0 else ("⬇️" if m["change_pct"] < 0 else "➖")
            line += f" ({arrow} {num(abs(m['change_pct']))}٪ عن اليوم السابق)"
        lines.append(line)
    lines.append("")
    if result["anomalies"]:
        lines.append(f"⚠️ أرقام شاذة ({len(result['anomalies'])}):")
        for a in result["anomalies"]:
            direction = "أعلى" if a["value"] > a["average"] else "أقل"
            lines.append(f"  - {a['metric']}: {num(a['value'])} وهو {direction} بكثير من المعتاد (المتوسط {num(a['average'])})")
    else:
        lines.append("✅ لا توجد أرقام شاذة اليوم.")
    return "\n".join(lines)
