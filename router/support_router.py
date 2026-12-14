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
from openai import OpenAI
from sqlmodel import create_engine, Session
from fastapi import APIRouter, Request, Depends, Form

import shutil
import uuid
BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

# 반복문 일단 돌려서, 제목 뽑고, 컨텐츠 뽑으면 끄읏;....
@router.get("/support/faq")
def support_faq_list(
    request: Request,
    keyword:str='',
    session: Session = Depends(get_session)
    ):
    print('너 잘들어오긴했니?')
    
    keyword=keyword.strip() #혹시 모를 공백 제거함

    # faq목록 조회해서 보여주면 끝
    faq=text(
       '''
       select faq_title,faq_content
       from faq
       where(
           :keyword=''
       )
       or faq_title like :search_keyword
       '''     
    )
    faq_list=session.exec(
        faq,
        params={
            'keyword':keyword,
            'search_keyword':'%'+keyword+'%'
            
        }
    ).mappings().fetchall()
    
    print(faq_list)
 

    return templates.TemplateResponse(
        request=request, 
        context={
            'faq_list':faq_list,
           'keyword':keyword
        },
        name="pages/support/faq_list.html"
        )
#검색을 form으로다가 하면 안될듯? 
    
    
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
            url='/auth/login',
            status_code=303
        )
    
    return templates.TemplateResponse(
        request=request, 
        name="pages/support/chat.html")

# ai 고객 센터 gpt rag 답변생성 하기

'''
chat_messages
chat_rooms 
 -> 이렇게 두개는 chatroom_code로 조인하면됩니다.
 생성일은 now로 들어갈꺼임
 멀티 턴이런 개념도 들어가야하고....
users랑 chat_rooms랑은 users_code로 조인

챗 룸에다가 대화내용 떄려넣기.
insert, 수정x일거고, 
'''

# ai랑 대화하는 곳이라고 설정

# @router.get('/chat')
# def support(
#     request: Request,
#     session: Session = Depends(get_session)
#     ):
    
#     user_code=user_code=request.session.get("user_code")
    
#     if not user_code:
#          return RedirectResponse(
#                    url='/auth/login',
#                    status_code=303
#         )
    
#     # 채팅 이력 조회해서 ~하는 흐름으로 설정...
#     sql=text('''
#          SELECT * 
#         FROM chat_rooms AS cr 
#         JOIN users AS u ON cr.user_code =:u.user_code;
    
#     ''')
    
#     result=session.exec(
#         sql,
#         params={
#           'user_code':user_code  
#         }
#     )
    
#     # 
    


   
    
    
    







# @router.get("/support/faq/detail")
# def support_faq_detail(request: Request):
#     return templates.TemplateResponse(request=request, name="pages/support/faq_detail.html")

# @router.get("/support/faq/items/2")
# def support_faq_detail_2(request: Request):
#     return templates.TemplateResponse(request=request, name="pages/support/faq_detail_2.html")

# @router.get("/support/faq/items/3")
# def support_faq_detail_3(request: Request):
#     return templates.TemplateResponse(request=request, name="pages/support/faq_detail_3.html")

# @router.get("/support/faq/items/4")
# def support_faq_detail_4(request: Request):
#     return templates.TemplateResponse(request=request, name="pages/support/faq_detail_4.html")

# @router.get("/support/faq/items/5")
# def support_faq_detail_5(request: Request):
#     return templates.TemplateResponse(request=request, name="pages/support/faq_detail_5.html")

# @router.get("/support/faq/items/6")
# def support_faq_detail_6(request: Request):
#     return templates.TemplateResponse(request=request, name="pages/support/faq_detail_6.html")
