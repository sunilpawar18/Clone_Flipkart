import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv
from OtpNum import otpN

load_dotenv()


def otpGenerator(receiver_email: str):

    otp = otpN()

    sender_email = os.getenv("SMTP_EMAIL")
    app_password = os.getenv("SMTP_APP_PASSWORD")

    if not sender_email or not app_password:
        raise RuntimeError("SMTP_EMAIL or SMTP_APP_PASSWORD missing")

    msg = EmailMessage()
    msg.set_content(
        f"Your OTP is {otp}. It will expire in 5 minutes."
    )

    msg["Subject"] = "OTP Verification"
    msg["From"] = sender_email
    msg["To"] = receiver_email

    with smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465,
        timeout=10
    ) as server:
        server.login(sender_email, app_password)
        server.send_message(msg)

    return otp
