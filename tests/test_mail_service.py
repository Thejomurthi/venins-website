import base64
import json
from urllib.error import URLError

import pytest

from app import create_app
from app.services.mail_service import NotificationDeliveryError, send_notification


class SuccessfulResponse:
    status = 201

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def make_brevo_app():
    app = create_app("testing")
    app.config.update(
        EMAIL_PROVIDER="brevo",
        BREVO_API_KEY="test-api-key",
        MAIL_DEFAULT_SENDER="VENINS PVT LTD <verified@example.com>",
    )
    return app


def test_brevo_notification_sends_resume_attachment(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return SuccessfulResponse()

    monkeypatch.setattr("app.services.mail_service.urlopen", fake_urlopen)
    app = make_brevo_app()
    with app.app_context():
        send_notification(
            "New application",
            "Applicant details",
            "sales@example.com",
            attachments=[("resume.pdf", "application/pdf", b"resume bytes")],
        )

    request = captured["request"]
    payload = json.loads(request.data)
    assert request.full_url == "https://api.brevo.com/v3/smtp/email"
    assert request.get_method() == "POST"
    assert request.headers["Api-key"] == "test-api-key"
    assert payload["sender"] == {"name": "VENINS PVT LTD", "email": "verified@example.com"}
    assert payload["to"] == [{"email": "sales@example.com"}]
    assert payload["attachment"] == [
        {"name": "resume.pdf", "content": base64.b64encode(b"resume bytes").decode("ascii")}
    ]
    assert captured["timeout"] == 15


def test_brevo_delivery_errors_are_reported(monkeypatch):
    def failed_urlopen(_request, timeout):
        raise URLError("provider unavailable")

    monkeypatch.setattr("app.services.mail_service.urlopen", failed_urlopen)
    app = make_brevo_app()
    with app.app_context(), pytest.raises(NotificationDeliveryError):
        send_notification("Subject", "Body", "sales@example.com")


def test_brevo_without_api_key_does_not_fall_back_to_smtp(monkeypatch):
    app = make_brevo_app()
    app.config["BREVO_API_KEY"] = ""
    smtp_calls = []
    monkeypatch.setattr("app.services.mail_service.mail.send", lambda _message: smtp_calls.append(True))

    with app.app_context(), pytest.raises(NotificationDeliveryError):
        send_notification("Subject", "Body", "sales@example.com")

    assert smtp_calls == []
