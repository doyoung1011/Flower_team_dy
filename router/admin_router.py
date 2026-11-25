"""admin 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

@router.get("/admin")
def admin_dashboard_index(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/dashboard/index.html")

@router.get("/admin/support")
def admin_support_list(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/support/list.html")

@router.get("/admin/support/detail")
def admin_support_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/support/detail.html")

@router.get("/admin/members")
def admin_members_list(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/members/list.html")

@router.get("/admin/members/detail")
def admin_members_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/members/detail.html")

@router.get("/admin/boards")
def admin_boards_list(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/boards/list.html")

@router.get("/admin/boards/detail")
def admin_boards_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/boards/detail.html")

@router.get("/admin/faq")
def admin_faq_list(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/list.html")

@router.get("/admin/faq/detail")
def admin_faq_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/detail.html")

@router.get("/admin/faq/write")
def admin_faq_write(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/write.html")

@router.get("/admin/faq/edit")
def admin_faq_edit(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/edit.html")

@router.get("/admin/travel")
def admin_travel_list(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/travel/list.html")

@router.get("/admin/travel/detail")
def admin_travel_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/travel/detail.html")

@router.get("/admin/travel/write")
def admin_travel_write(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/travel/write.html")

@router.get("/admin/travel/edit")
def admin_travel_edit(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/travel/edit.html")

@router.get("/admin/llm")
def admin_llm_list(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/llm/list.html")

@router.get("/admin/llm/detail")
def admin_llm_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/llm/detail.html")

@router.get("/admin/faq/items/2/edit")
def admin_faq_edit_2(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/edit_2.html")

@router.get("/admin/faq/items/2")
def admin_faq_detail_2(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/detail_2.html")

@router.get("/admin/faq/items/3/edit")
def admin_faq_edit_3(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/edit_3.html")

@router.get("/admin/faq/items/3")
def admin_faq_detail_3(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/detail_3.html")

@router.get("/admin/faq/items/4/edit")
def admin_faq_edit_4(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/edit_4.html")

@router.get("/admin/faq/items/4")
def admin_faq_detail_4(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/detail_4.html")

@router.get("/admin/faq/items/5/edit")
def admin_faq_edit_5(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/edit_5.html")

@router.get("/admin/faq/items/5")
def admin_faq_detail_5(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/detail_5.html")

@router.get("/admin/faq/items/6/edit")
def admin_faq_edit_6(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/edit_6.html")

@router.get("/admin/faq/items/6")
def admin_faq_detail_6(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/detail_6.html")

@router.get("/admin/support/answered")
def admin_support_answered(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/support/answered.html")

@router.get("/admin/support/pending-review")
def admin_support_pending_review(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/support/pending_review.html")

@router.get("/admin/members/users/2")
def admin_members_detail_2(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/members/detail_2.html")

@router.get("/admin/members/users/3")
def admin_members_detail_3(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/members/detail_3.html")

@router.get("/admin/members/users/4")
def admin_members_detail_4(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/members/detail_4.html")

@router.get("/admin/members/users/5")
def admin_members_detail_5(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/members/detail_5.html")

@router.get("/admin/members/users/6")
def admin_members_detail_6(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/members/detail_6.html")

@router.get("/admin/members/users/7")
def admin_members_detail_7(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/members/detail_7.html")

@router.get("/admin/members/users/8")
def admin_members_detail_8(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/members/detail_8.html")

@router.get("/admin/members/users/9")
def admin_members_detail_9(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/members/detail_9.html")

@router.get("/admin/members/users/10")
def admin_members_detail_10(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/members/detail_10.html")
