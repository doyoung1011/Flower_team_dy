"""support 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Request
from fastapi import APIRouter, Request, Depends, Form, UploadFile, File
from fastapi.templating import Jinja2Templates
from fastapi import Depends,UploadFile,File
from fastapi.responses import JSONResponse
from sqlmodel import Session
from database import get_session
from fastapi import APIRouter, Depends, Request
from config import DATABASE_URL
from sqlalchemy import text
from datetime import datetime
from fastapi.responses import RedirectResponse,HTMLResponse

from sqlmodel import create_engine, Session
from fastapi import APIRouter, Request, Depends, Form

import shutil
import uuid
BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

@router.get("/support")
# 중독예방상담센터 조회하는 곳
def support_chat(
    request: Request,
    session: Session = Depends(get_session)
    ):
    
    user_code=request.session.get('user_code')
    
    # 만약에 로그인 안하고 상담센터 오면 반품시킴
    if not user_code:
        return RedirectResponse(
            url='/auth/login'
        )
    
    
    return templates.TemplateResponse(
        request=request, 
        name="pages/support/chat.html")




# FAQ 목록 보여주는 곳인데
# HTML에 하드 코딩 X 하고 DB로 관리를 수행함..?
@router.get("/support/faq")
def support_faq_list(request: Request):
    return templates.TemplateResponse(
        request=request, 
        name="pages/support/faq_list.html"
        )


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
