from dataclasses import dataclass
import hashlib
import hmac
import os
import secrets
import smtplib
from email.message import EmailMessage


@dataclass(frozen=True)
class SMTPConfig:
    host: str
    port: int
    username: str
    app_password: str
    timeout: float = 10.0

    @classmethod
    def from_env(cls) -> "SMTPConfig":
        username = os.getenv("SMTP_EMAIL", "").strip()
        app_password = os.getenv("SMTP_APP_PASSWORD", "").strip()
        if not username or not app_password:
            raise RuntimeError("SMTP_EMAIL or SMTP_APP_PASSWORD is missing")
        return cls(
            host=os.getenv("SMTP_HOST", "smtp.gmail.com").strip(),
            port=int(os.getenv("SMTP_PORT", "465")),
            username=username,
            app_password=app_password,
            timeout=float(os.getenv("SMTP_TIMEOUT", "10.0")),
        )


def generate_otp(length: int = 6) -> str:
    if length < 4 or length > 10:
        raise ValueError("OTP length must be between 4 and 10")
    return f"{secrets.randbelow(10**length):0{length}d}"


def hash_otp(otp: str, pepper: str) -> str:
    return hmac.new(pepper.encode("utf-8"), otp.encode("utf-8"), hashlib.sha256).hexdigest()


def _validate_email(address: str) -> str:
    cleaned = address.strip()
    if not cleaned or "@" not in cleaned or "\r" in cleaned or "\n" in cleaned:
        raise ValueError("Invalid recipient email address")
    return cleaned


def send_otp_email(
    receiver_email: str,
    otp: str,
    *,
    ttl_minutes: int = 5,
    config: SMTPConfig | None = None,
) -> None:
    recipient = _validate_email(receiver_email)
    cfg = config or SMTPConfig.from_env()

    msg = EmailMessage()
    msg.set_content(
        f"Your verification code is {otp}. It expires in {ttl_minutes} minutes.\n"
        "If you did not request this code, you can ignore this email."
    )
    msg["Subject"] = "OTP Verification"
    msg["From"] = cfg.username
    msg["To"] = recipient

    try:
        with smtplib.SMTP_SSL(cfg.host, cfg.port, timeout=cfg.timeout) as server:
            server.login(cfg.username, cfg.app_password)
            server.send_message(msg)
    except smtplib.SMTPException as exc:
        raise RuntimeError("Failed to deliver OTP email") from exc


def issue_otp(
    receiver_email: str,
    *,
    pepper: str,
    ttl_minutes: int = 5,
    config: SMTPConfig | None = None,
) -> str:
    """Send an OTP and return its HMAC hash for storage (never return plaintext OTP)."""
    otp = generate_otp()
    send_otp_email(receiver_email, otp, ttl_minutes=ttl_minutes, config=config)
    return hash_otp(otp, pepper)
