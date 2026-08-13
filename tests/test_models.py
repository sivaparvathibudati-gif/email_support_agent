import pytest
from pydantic import ValidationError

from app.models.email_models import EmailAnalysis, KeyInformation


def test_empty_extracted_values_become_none() -> None:
    information = KeyInformation(
        customer_name="",
        order_id=None,
        product=" Laptop ",
        issue="Delivery delay",
        date="five days ago",
        amount="   ",
        requested_action="Check delivery",
    )
    assert information.customer_name is None
    assert information.amount is None
    assert information.product == "Laptop"


def test_invalid_enum_value_is_rejected() -> None:
    with pytest.raises(ValidationError):
        EmailAnalysis.model_validate(
            {
                "intent": "Delivery delay",
                "category": "Shipping-ish",
                "sentiment": "Negative",
                "priority": "Urgent",
                "summary": "An order is delayed.",
                "key_information": {
                    "customer_name": None,
                    "order_id": None,
                    "product": None,
                    "issue": "Delay",
                    "date": None,
                    "amount": None,
                    "requested_action": None,
                },
                "recommended_action": "Request the order ID.",
                "response": "Please provide your order ID.",
            }
        )
