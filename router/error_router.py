"""error 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

@router.get("/error")
def error_index(request: Request):
    return templates.TemplateResponse(request=request, name="pages/error/index.html")

@router.get("/error/login-required")
def error_login_required(request: Request):
    return templates.TemplateResponse(request=request, name="pages/error/login_required.html")

@router.get("/error/session-expired")
def error_session_expired(request: Request):
    return templates.TemplateResponse(request=request, name="pages/error/session_expired.html")

@router.get("/error/forbidden")
def error_forbidden(request: Request):
    return templates.TemplateResponse(request=request, name="pages/error/forbidden.html")

@router.get("/error/not-found")
def error_not_found(request: Request):
    return templates.TemplateResponse(request=request, name="pages/error/not_found.html")

@router.get("/error/validation")
def error_validation(request: Request):
    return templates.TemplateResponse(request=request, name="pages/error/validation.html")

@router.get("/error/empty-results")
def error_empty_results(request: Request):
    return templates.TemplateResponse(request=request, name="pages/error/empty_results.html")

@router.get("/error/ai-failed")
def error_ai_failed(request: Request):
    return templates.TemplateResponse(request=request, name="pages/error/ai_failed.html")

@router.get("/error/api-failed")
def error_api_failed(request: Request):
    return templates.TemplateResponse(request=request, name="pages/error/api_failed.html")

@router.get("/error/save-failed")
def error_save_failed(request: Request):
    return templates.TemplateResponse(request=request, name="pages/error/save_failed.html")

@router.get("/error/update-failed")
def error_update_failed(request: Request):
    return templates.TemplateResponse(request=request, name="pages/error/update_failed.html")

@router.get("/error/delete-failed")
def error_delete_failed(request: Request):
    return templates.TemplateResponse(request=request, name="pages/error/delete_failed.html")
