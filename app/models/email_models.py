"""Validated request and response contracts for email analysis."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Category(str, Enum):
    ORDER_INQUIRY = "Order inquiry"
    DELIVERY_ISSUE = "Delivery issue"
    REFUND_REQUEST = "Refund request"
    CANCELLATION_REQUEST = "Cancellation request"
    PRODUCT_COMPLAINT = "Product complaint"
    TECHNICAL_SUPPORT = "Technical support"
    PAYMENT_ISSUE = "Payment issue"
    ACCOUNT_ISSUE = "Account issue"
    PASSWORD_LOGIN_ISSUE = "Password/login issue"
    SUBSCRIPTION_ISSUE = "Subscription issue"
    GENERAL_INQUIRY = "General inquiry"
    OTHER = "Other"


class Sentiment(str, Enum):
    POSITIVE = "Positive"
    NEUTRAL = "Neutral"
    NEGATIVE = "Negative"


class Priority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class EmailRequest(StrictModel):
    email: str = Field(min_length=1, description="Customer email to analyze")

    @field_validator("email")
    @classmethod
    def email_must_contain_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Please enter a customer email before analyzing.")
        return cleaned


class KeyInformation(StrictModel):
    customer_name: str | None = Field(description="Customer name exactly as stated")
    order_id: str | None = Field(description="Order identifier exactly as stated")
    product: str | None = Field(description="Product or service mentioned")
    issue: str | None = Field(description="Main reported issue")
    date: str | None = Field(description="Date or relative time exactly as stated")
    amount: str | None = Field(description="Amount including currency exactly as stated")
    requested_action: str | None = Field(description="Action requested by the customer")

    @field_validator("*")
    @classmethod
    def empty_strings_become_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class AnalysisContext(StrictModel):
    intent: str = Field(min_length=1, max_length=120)
    category: Category
    sentiment: Sentiment
    priority: Priority
    summary: str = Field(min_length=1, max_length=500)
    key_information: KeyInformation
    recommended_action: str = Field(min_length=1, max_length=500)


class EmailAnalysis(AnalysisContext):
    response: str = Field(min_length=1, max_length=4_000)


class RegenerateRequest(EmailRequest):
    analysis: AnalysisContext


class RegeneratedResponse(StrictModel):
    response: str = Field(min_length=1, max_length=4_000)


class AnalyzeSuccess(StrictModel):
    success: bool = True
    analysis: EmailAnalysis


class RegenerateSuccess(StrictModel):
    success: bool = True
    result: RegeneratedResponse


class ErrorDetail(StrictModel):
    code: str
    message: str


class ErrorResponse(StrictModel):
    success: bool = False
    error: ErrorDetail
