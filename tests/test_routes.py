from fastapi.testclient import TestClient

from app.main import app
from app.models.email_models import (
    AnalysisContext,
    Category,
    EmailAnalysis,
    KeyInformation,
    Priority,
    RegeneratedResponse,
    Sentiment,
)
from app.routes.dashboard import get_gemini_service
from app.services.gemini_service import GeminiServiceError


def sample_analysis() -> EmailAnalysis:
    return EmailAnalysis(
        intent="Delivery delay",
        category=Category.DELIVERY_ISSUE,
        sentiment=Sentiment.NEGATIVE,
        priority=Priority.HIGH,
        summary="The customer's laptop has not arrived after five days.",
        key_information=KeyInformation(
            customer_name=None,
            order_id=None,
            product="Laptop",
            issue="Delivery delay",
            date="Five days ago",
            amount=None,
            requested_action="Check delivery status",
        ),
        recommended_action="Request the order ID and check delivery status.",
        response="Dear Customer, please provide your order ID so our team can assist you.",
    )


class FakeGeminiService:
    async def analyze(self, email: str) -> EmailAnalysis:
        return sample_analysis()

    async def regenerate(
        self, email: str, analysis: AnalysisContext
    ) -> RegeneratedResponse:
        return RegeneratedResponse(
            response="Dear Customer, we understand the delay is frustrating. Please share your order ID."
        )


class FailingGeminiService:
    async def analyze(self, email: str) -> EmailAnalysis:
        raise GeminiServiceError(
            "RATE_LIMITED",
            "The AI service is busy. Please wait a moment and try again.",
            429,
        )


client = TestClient(app)


def teardown_function() -> None:
    app.dependency_overrides.clear()


def test_dashboard_loads() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "Email Support Agent" in response.text
    assert "Analyze email" in response.text
    assert "default-src 'self'" in response.headers["content-security-policy"]


def test_empty_email_returns_consistent_error() -> None:
    response = client.post("/api/analyze", json={"email": "  "})
    assert response.status_code == 422
    assert response.json() == {
        "success": False,
        "error": {
            "code": "INVALID_INPUT",
            "message": "Please enter a customer email before analyzing.",
        },
    }


def test_analyze_response_structure() -> None:
    app.dependency_overrides[get_gemini_service] = FakeGeminiService
    response = client.post(
        "/api/analyze",
        json={"email": "My laptop is five days late."},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["analysis"]["category"] == "Delivery issue"
    assert body["analysis"]["key_information"]["order_id"] is None
    assert response.headers["cache-control"] == "no-store"


def test_regenerate_returns_only_new_response() -> None:
    app.dependency_overrides[get_gemini_service] = FakeGeminiService
    analysis = sample_analysis().model_dump(mode="json")
    analysis.pop("response")
    response = client.post(
        "/api/regenerate",
        json={"email": "My laptop is five days late.", "analysis": analysis},
    )
    assert response.status_code == 200
    assert response.json()["result"]["response"].startswith("Dear Customer")


def test_service_error_is_sanitized() -> None:
    app.dependency_overrides[get_gemini_service] = FailingGeminiService
    response = client.post("/api/analyze", json={"email": "Where is my order?"})
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "RATE_LIMITED"
