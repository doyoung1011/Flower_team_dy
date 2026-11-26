"""mypage 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent.parent

# 마이페이지 전체 경로의 로그인 여부 확인
def require_login(request: Request):
    if not request.session.get('user_id'):
        raise HTTPException(
            status_code=303,
            headers={'Location': '/error/login-required'}
        )

router = APIRouter(dependencies=[Depends(require_login)])
templates = Jinja2Templates(directory=str(BASE_DIR))

@router.get("/mypage")
def mypage_profile(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/profile.html")

@router.get("/mypage/verify")
def mypage_verify(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/verify.html")

@router.get("/mypage/edit")
def mypage_edit(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/edit.html")

@router.get("/mypage/contact")
def mypage_contact(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/contact.html")

@router.get("/mypage/plans")
def mypage_plans(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/plans.html")

@router.get("/mypage/plans/detail")
def mypage_plan_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/plan_detail.html")

@router.get("/mypage/bookmarks")
def mypage_bookmarks(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/bookmarks.html")

@router.get("/mypage/posts")
def mypage_posts(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/posts.html")

@router.get("/mypage/comments")
def mypage_comments(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/comments.html")

@router.get("/mypage/drafts")
def mypage_drafts(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/drafts.html")

@router.get("/mypage/history")
def mypage_history(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/history.html")

@router.get("/mypage/tickets")
def mypage_tickets(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/tickets.html")

@router.get("/mypage/tickets/detail")
def mypage_ticket_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/ticket_detail.html")

@router.get("/mypage/tickets/answered")
def mypage_ticket_answered(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/ticket_answered.html")

@router.get("/mypage/plans/jeju")
def mypage_plan_jeju(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/plan_jeju.html")

@router.get("/mypage/plans/seoul")
def mypage_plan_seoul(request: Request):
    return templates.TemplateResponse(request=request, name="pages/mypage/plan_seoul.html")
