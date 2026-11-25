"""auth 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

@router.get("/auth/login")
def auth_login(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/login.html")

@router.get("/auth/terms")
def auth_terms(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/terms.html")

@router.get("/auth/account")
def auth_account(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/account.html")

@router.get("/auth/verification")
def auth_verification(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/verification.html")

@router.get("/auth/phone")
def auth_phone(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/phone.html")

@router.get("/auth/email")
def auth_email(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/email.html")

@router.get("/auth/find-id")
def auth_find_id(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/find_id.html")

@router.get("/auth/reset-password")
def auth_reset_password(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/reset_password.html")

@router.get("/preview/terms")
def preview_terms(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/terms.html")
