import pytest
from pydantic import ValidationError

from app.models.email_models import EmailRequest
from app.utils.validators import validate_email_length


def test_empty_email_is_rejected() -> None:
    with pytest.raises(ValidationError):
        EmailRequest(email="   ")


def test_valid_email_is_trimmed() -> None:
    request = EmailRequest(email="  Please check order ABC-123.  ")
    assert request.email == "Please check order ABC-123."


def test_excessively_long_email_is_rejected() -> None:
    request = EmailRequest(email="a" * 11)
    with pytest.raises(ValueError, match="too long"):
        validate_email_length(request, max_chars=10)


def test_email_at_limit_is_accepted() -> None:
    request = EmailRequest(email="a" * 10)
    assert validate_email_length(request, max_chars=10) == "a" * 10
