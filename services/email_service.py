from __future__ import annotations

import smtplib
from email.message import EmailMessage
from email.utils import formataddr

from config import settings


def send_email(
    to_email: str,
    subject: str,
    text: str,
) -> None:
    message = EmailMessage()

    message["From"] = formataddr(
        (
            settings.smtp_from_name,
            settings.smtp_from_email,
        )
    )
    message["To"] = to_email
    message["Subject"] = subject

    message.set_content(text)

    with smtplib.SMTP(
        settings.smtp_host,
        settings.smtp_port,
        timeout=30,
    ) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()

        smtp.login(
            settings.smtp_username,
            settings.smtp_password,
        )

        smtp.send_message(message)


def send_verification_code(
    to_email: str,
    code: str,
) -> None:
    subject = "Код подтверждения — DriveProxy"

    text = (
        "Здравствуйте!\n\n"
        "Для завершения регистрации в DriveProxy "
        "используйте код подтверждения:\n\n"
        f"{code}\n\n"
        "Код действителен в течение 10 минут.\n"
        "Никому не сообщайте этот код.\n\n"
        "Если вы не регистрировались в DriveProxy, "
        "просто проигнорируйте это письмо.\n\n"
        "С уважением,\n"
        "команда DriveProxy\n\n"
        "Это автоматическое сообщение. "
        "Отвечать на него не нужно."
    )

    send_email(
        to_email=to_email,
        subject=subject,
        text=text,
    )