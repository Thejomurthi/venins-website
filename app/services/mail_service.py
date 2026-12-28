import base64
import json
import smtplib
from collections.abc import Sequence
from email.utils import parseaddr
from urllib.error import URLError
from urllib.request import Request, urlopen

from flask import current_app
from flask_mail import Message

from app.extensions import mail


class NotificationDeliveryError(RuntimeError):
    pass


def send_notification(
    subject: str,
    body: str,
    recipient: str,
    attachments: Sequence[tuple[str, str, bytes]] = (),
) -> None:
    provider = current_app.config.get("EMAIL_PROVIDER", "smtp")
    if provider == "brevo":
        _send_with_brevo(subject, body, recipient, attachments)
        return
    if provider != "smtp":
        current_app.logger.error("Unsupported email provider: %s", provider)
        raise NotificationDeliveryError("Email notification could not be delivered")

    message = Message(subject=subject, recipients=[recipient], body=body)
    for filename, content_type, data in attachments:
        message.attach(filename, content_type, data)
    try:
        mail.send(message)
    except (smtplib.SMTPException, OSError) as exc:
        current_app.logger.exception("Unable to deliver email notification")
        raise NotificationDeliveryError("Email notification could not be delivered") from exc


def _send_with_brevo(
    subject: str,
    body: str,
    recipient: str,
    attachments: Sequence[tuple[str, str, bytes]],
) -> None:
    api_key = current_app.config.get("BREVO_API_KEY")
    if not api_key:
        current_app.logger.error("Brevo email provider selected without an API key")
        raise NotificationDeliveryError("Email notification could not be delivered")

    sender_name, sender_email = parseaddr(current_app.config["MAIL_DEFAULT_SENDER"])
    if not sender_email:
        current_app.logger.error("Brevo email provider requires a valid sender address")
        raise NotificationDeliveryError("Email notification could not be delivered")

    payload = {
        "sender": {
            "name": sender_name or current_app.config["MAIL_DEFAULT_SENDER_NAME"],
            "email": sender_email,
        },
        "to": [{"email": recipient}],
        "subject": subject,
        "textContent": body,
    }
    if attachments:
        payload["attachment"] = [
            {"name": filename, "content": base64.b64encode(data).decode("ascii")}
            for filename, _content_type, data in attachments
        ]

    request = Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=15) as response:
            if not 200 <= response.status < 300:
                raise NotificationDeliveryError("Email notification could not be delivered")
    except (URLError, TimeoutError, OSError) as exc:
        current_app.logger.exception("Unable to deliver email notification through Brevo")
        raise NotificationDeliveryError("Email notification could not be delivered") from exc
