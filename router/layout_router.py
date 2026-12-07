"""layout 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

@router.get("/layout/user")
def preview_user_layout(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/user_layout.html")

@router.get("/layout/admin")
def preview_admin_layout(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/admin_layout.html")

@router.get("/preview/states")
def preview_states(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/states.html")

@router.get("/preview/components")
def preview_components(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/components.html")

@router.get("/preview/search-states")
def preview_search_states(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/search_states.html")

@router.get("/preview/credits")
def preview_credits(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/credits.html")

@router.get("/preview")
def preview_index(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/index.html")

@router.get("/preview/info")
def preview_info(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/info.html")

@router.get("/preview/terms")
def preview_terms(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="pages/preview/terms.html"
    )
