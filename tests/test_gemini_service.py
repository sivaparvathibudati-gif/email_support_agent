import asyncio

import pytest

from app.config import Settings
from app.models.email_models import EmailAnalysis
from app.services import gemini_service
from app.services.gemini_service import GeminiService, GeminiServiceError


VALID_OUTPUT = """{
  "intent": "Delivery delay",
  "category": "Delivery issue",
  "sentiment": "Negative",
  "priority": "High",
  "summary": "The laptop has not arrived after five days.",
  "key_information": {
    "customer_name": null,
    "order_id": null,
    "product": "Laptop",
    "issue": "Delivery delay",
    "date": "Five days ago",
    "amount": null,
    "requested_action": "Check delivery status"
  },
  "recommended_action": "Request the order ID and check delivery status.",
  "response": "Dear Customer, please provide your order ID so our team can assist."
}"""


def settings(api_key: str | None = "test-key") -> Settings:
    return Settings(
        app_name="Test",
        gemini_api_key=api_key,
        gemini_model="gemini-test",
        max_email_chars=10_000,
        request_timeout_seconds=5,
    )


class FakeInteraction:
    def __init__(self, output_text: str) -> None:
        self.output_text = output_text


class FakeInteractions:
    def __init__(self, output_text: str, captured: dict) -> None:
        self.output_text = output_text
        self.captured = captured

    def create(self, **kwargs):
        self.captured.update(kwargs)
        return FakeInteraction(self.output_text)


class FailingInteractions:
    def __init__(self, error: Exception) -> None:
        self.error = error

    def create(self, **kwargs):
        raise self.error


class FakeClient:
    def __init__(self, output_text: str, captured: dict, **kwargs) -> None:
        captured["client_api_key"] = kwargs.get("api_key")
        self.interactions = FakeInteractions(output_text, captured)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        return None


class FailingClient:
    def __init__(self, error: Exception, **kwargs) -> None:
        self.interactions = FailingInteractions(error)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        return None


def test_analysis_uses_stateless_structured_interaction(monkeypatch) -> None:
    captured: dict = {}
    monkeypatch.setattr(
        gemini_service.genai,
        "Client",
        lambda **kwargs: FakeClient(VALID_OUTPUT, captured, **kwargs),
    )

    result = asyncio.run(GeminiService(settings()).analyze("My laptop is late."))

    assert isinstance(result, EmailAnalysis)
    assert captured["store"] is False
    assert captured["model"] == "gemini-test"
    assert captured["response_format"][0]["mime_type"] == "application/json"
    assert "schema" in captured["response_format"][0]
    assert "My laptop is late." in captured["input"]


def test_invalid_ai_output_is_handled(monkeypatch) -> None:
    monkeypatch.setattr(
        gemini_service.genai,
        "Client",
        lambda **kwargs: FakeClient("not json", {}, **kwargs),
    )

    with pytest.raises(GeminiServiceError) as exc_info:
        asyncio.run(GeminiService(settings()).analyze("Where is my order?"))

    assert exc_info.value.code == "INVALID_AI_OUTPUT"


def test_missing_api_key_is_reported_without_calling_gemini() -> None:
    with pytest.raises(GeminiServiceError) as exc_info:
        asyncio.run(GeminiService(settings(api_key=None)).analyze("Where is my order?"))

    assert exc_info.value.code == "AI_NOT_CONFIGURED"


def test_interactions_permission_error_is_mapped(monkeypatch) -> None:
    class PermissionErrorFromSdk(Exception):
        status_code = 403

    monkeypatch.setattr(
        gemini_service.genai,
        "Client",
        lambda **kwargs: FailingClient(PermissionErrorFromSdk("denied"), **kwargs),
    )

    with pytest.raises(GeminiServiceError) as exc_info:
        asyncio.run(GeminiService(settings()).analyze("Where is my order?"))

    assert exc_info.value.code == "PROJECT_ACCESS_DENIED"
    assert exc_info.value.status_code == 503


def test_wrapped_connection_error_is_mapped(monkeypatch) -> None:
    class APIConnectionError(Exception):
        pass

    monkeypatch.setattr(
        gemini_service.genai,
        "Client",
        lambda **kwargs: FailingClient(APIConnectionError("blocked"), **kwargs),
    )

    with pytest.raises(GeminiServiceError) as exc_info:
        asyncio.run(GeminiService(settings()).analyze("Where is my order?"))

    assert exc_info.value.code == "NETWORK_ERROR"
