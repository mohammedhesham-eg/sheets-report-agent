"""قراءة الإعدادات من متغيرات البيئة (و .env اختياري). كل القيم لها افتراضي يشتغل بدون مفاتيح."""
import os
from dataclasses import dataclass, field
from pathlib import Path


def load_dotenv(path=".env"):
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


@dataclass
class Config:
    sheet_id: str = ""
    sheet_gid: str = "0"
    csv_fallback: str = "data/sample.csv"
    output_dir: str = "output"
    z_threshold: float = 3.5
    min_history: int = 5
    retries: int = 3
    backoff: float = 1.0
    channels: list = field(default_factory=lambda: ["file"])
    telegram_token: str = ""
    telegram_chat_id: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    mail_from: str = ""
    mail_to: str = ""
    schedule_time: str = "08:00"
    log_file: str = "output/agent.log"

    @classmethod
    def from_env(cls):
        e = os.environ.get
        return cls(
            sheet_id=e("SHEET_ID", ""),
            sheet_gid=e("SHEET_GID", "0"),
            csv_fallback=e("CSV_FALLBACK", "data/sample.csv"),
            output_dir=e("OUTPUT_DIR", "output"),
            z_threshold=float(e("Z_THRESHOLD", "3.5")),
            min_history=int(e("MIN_HISTORY", "5")),
            retries=int(e("RETRIES", "3")),
            backoff=float(e("BACKOFF_SECONDS", "1.0")),
            channels=[c.strip() for c in e("CHANNELS", "file").split(",") if c.strip()],
            telegram_token=e("TELEGRAM_BOT_TOKEN", ""),
            telegram_chat_id=e("TELEGRAM_CHAT_ID", ""),
            smtp_host=e("SMTP_HOST", ""),
            smtp_port=int(e("SMTP_PORT", "587")),
            smtp_user=e("SMTP_USER", ""),
            smtp_password=e("SMTP_PASSWORD", ""),
            mail_from=e("MAIL_FROM", ""),
            mail_to=e("MAIL_TO", ""),
            schedule_time=e("SCHEDULE_TIME", "08:00"),
            log_file=e("LOG_FILE", "output/agent.log"),
        )
