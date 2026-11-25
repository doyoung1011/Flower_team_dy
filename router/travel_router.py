"""travel 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

@router.get("/travel/list")
def travel_list(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/list.html")

@router.get("/travel/detail")
def travel_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/detail.html")

@router.get("/travel/places/2")
def travel_place_02(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_02.html")

@router.get("/travel/places/3")
def travel_place_03(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_03.html")

@router.get("/travel/places/4")
def travel_place_04(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_04.html")

@router.get("/travel/places/5")
def travel_place_05(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_05.html")

@router.get("/travel/places/6")
def travel_place_06(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_06.html")

@router.get("/travel/places/7")
def travel_place_07(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_07.html")

@router.get("/travel/places/8")
def travel_place_08(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_08.html")

@router.get("/travel/places/9")
def travel_place_09(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_09.html")

@router.get("/travel/places/10")
def travel_place_10(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_10.html")

@router.get("/travel/places/11")
def travel_place_11(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_11.html")

@router.get("/travel/places/12")
def travel_place_12(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_12.html")

@router.get("/travel/places/13")
def travel_place_13(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_13.html")

@router.get("/travel/places/14")
def travel_place_14(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_14.html")

@router.get("/travel/places/15")
def travel_place_15(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_15.html")
