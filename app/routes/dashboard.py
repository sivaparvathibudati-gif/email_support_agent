"""Dashboard page and JSON API routes."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config import Settings, get_settings
from app.models.email_models import (
    AnalysisContext,
    AnalyzeSuccess,
    EmailRequest,
    RegenerateRequest,
    RegeneratedResponse,
    RegenerateSuccess,
)
from app.services.gemini_service import GeminiService
from app.utils.validators import validate_email_length


router = APIRouter()
templates = Jinja2Templates(
    directory=Path(__file__).resolve().parents[2] / "templates"
)


def get_gemini_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> GeminiService:
    return GeminiService(settings)


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
async def dashboard(request: Request) -> HTMLResponse:
    settings = get_settings()
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "app_name": settings.app_name,
            "max_email_chars": settings.max_email_chars,
        },
    )


@router.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/api/analyze", response_model=AnalyzeSuccess, tags=["email"])
async def analyze_email(
    payload: EmailRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    service: Annotated[GeminiService, Depends(get_gemini_service)],
) -> AnalyzeSuccess:
    email = validate_email_length(payload, settings.max_email_chars)
    analysis = await service.analyze(email)
    return AnalyzeSuccess(analysis=analysis)


@router.post("/api/regenerate", response_model=RegenerateSuccess, tags=["email"])
async def regenerate_response(
    payload: RegenerateRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    service: Annotated[GeminiService, Depends(get_gemini_service)],
) -> RegenerateSuccess:
    email = validate_email_length(payload, settings.max_email_chars)
    analysis = AnalysisContext.model_validate(payload.analysis)
    result: RegeneratedResponse = await service.regenerate(email, analysis)
    return RegenerateSuccess(result=result)
