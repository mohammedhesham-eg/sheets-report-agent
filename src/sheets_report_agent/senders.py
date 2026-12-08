"""قنوات الإرسال: file (دايمًا شغالة)، telegram، email. فشل قناة لا يوقف باقي القنوات."""
import json
import logging
import smtplib
import urllib.request
from email.message import EmailMessage
from pathlib import Path

from .retry import with_retry

log = logging.getLogger("agent")


def send_file(cfg, text, day):
    out = Path(cfg.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"report-{day}.txt"
    path.write_text(text, encoding="utf-8")
    return str(path)


def _telegram_post(token, chat_id, text):
    data = json.dumps({"chat_id": chat_id, "text": text}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        if r.status != 200:
            raise RuntimeError(f"telegram status {r.status}")


def send_telegram(cfg, text, day, post=_telegram_post, sleep=None):
    if not (cfg.telegram_token and cfg.telegram_chat_id):
        raise RuntimeError("إعدادات تليجرام ناقصة (TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID)")
    kw = {} if sleep is None else {"sleep": sleep}
    with_retry(lambda: post(cfg.telegram_token, cfg.telegram_chat_id, text), cfg.retries, cfg.backoff,
               what="إرسال تليجرام", **kw)
    return "telegram"


def _smtp_send(cfg, msg):
    with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=20) as s:
        s.starttls()
        if cfg.smtp_user:
            s.login(cfg.smtp_user, cfg.smtp_password)
        s.send_message(msg)


def send_email(cfg, text, day, smtp=_smtp_send, sleep=None):
    if not (cfg.smtp_host and cfg.mail_to):
        raise RuntimeError("إعدادات الإيميل ناقصة (SMTP_HOST / MAIL_TO)")
    msg = EmailMessage()
    msg["Subject"] = f"الملخص اليومي {day}"
    msg["From"] = cfg.mail_from or cfg.smtp_user
    msg["To"] = cfg.mail_to
    msg.set_content(text, charset="utf-8")
    kw = {} if sleep is None else {"sleep": sleep}
    with_retry(lambda: smtp(cfg, msg), cfg.retries, cfg.backoff, what="إرسال إيميل", **kw)
    return "email"


CHANNELS = {"file": send_file, "telegram": send_telegram, "email": send_email}


def dispatch(cfg, text, day):
    """يرسل على كل القنوات المطلوبة. يرجع {channel: ok/error}. ملف الإخراج دايمًا يتكتب كنسخة أمان."""
    results = {}
    channels = list(dict.fromkeys(cfg.channels + ["file"]))
    for ch in channels:
        fn = CHANNELS.get(ch)
        if not fn:
            results[ch] = "قناة غير معروفة"
            log.error("قناة غير معروفة: %s", ch)
            continue
        try:
            fn(cfg, text, day)
            results[ch] = "ok"
            log.info("تم الإرسال عبر %s", ch)
        except Exception as exc:  # noqa: BLE001
            results[ch] = f"فشل: {exc}"
            log.error("فشل الإرسال عبر %s: %s", ch, exc)
    return results
