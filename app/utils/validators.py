"""Input validation that depends on application configuration."""

from app.models.email_models import EmailRequest


def validate_email_length(request: EmailRequest, max_chars: int) -> str:
    """Return the cleaned email or raise ValueError when it is too long."""
    if len(request.email) > max_chars:
        raise ValueError(
            f"The customer email is too long. Please keep it under {max_chars:,} characters."
        )
    return request.email
