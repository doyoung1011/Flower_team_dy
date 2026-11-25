"""planner 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

@router.get("/planner")
def planner_input(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/input.html")

@router.get("/planner/result")
def planner_result(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/result.html")

@router.get("/planner/personalized")
def planner_personalized(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/personalized.html")

@router.get("/planner/edit")
def planner_edit(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit.html")

@router.get("/planner/edit-result")
def planner_edit_result(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit_result.html")

@router.get("/preview/result-2")
def preview_result_2(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/result_2.html")

@router.get("/preview/result-3")
def preview_result_3(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/result_3.html")

@router.get("/planner/edit/jeju")
def planner_edit_jeju(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit_jeju.html")

@router.get("/planner/edit-result/jeju")
def planner_edit_result_jeju(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit_result_jeju.html")

@router.get("/planner/edit/seoul")
def planner_edit_seoul(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit_seoul.html")

@router.get("/planner/edit-result/seoul")
def planner_edit_result_seoul(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit_result_seoul.html")
