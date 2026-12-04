"""support 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

@router.get("/support")
# 중독예방상담센터
def support_chat(request: Request):
    return templates.TemplateResponse(
        request=request, 
        name="pages/support/chat.html")

@router.get("/support/faq")
def support_faq_list(request: Request):
    return templates.TemplateResponse(request=request, name="pages/support/faq_list.html")

@router.get("/support/faq/detail")
def support_faq_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/support/faq_detail.html")

@router.get("/support/faq/items/2")
def support_faq_detail_2(request: Request):
    return templates.TemplateResponse(request=request, name="pages/support/faq_detail_2.html")

@router.get("/support/faq/items/3")
def support_faq_detail_3(request: Request):
    return templates.TemplateResponse(request=request, name="pages/support/faq_detail_3.html")

@router.get("/support/faq/items/4")
def support_faq_detail_4(request: Request):
    return templates.TemplateResponse(request=request, name="pages/support/faq_detail_4.html")

@router.get("/support/faq/items/5")
def support_faq_detail_5(request: Request):
    return templates.TemplateResponse(request=request, name="pages/support/faq_detail_5.html")

@router.get("/support/faq/items/6")
def support_faq_detail_6(request: Request):
    return templates.TemplateResponse(request=request, name="pages/support/faq_detail_6.html")
