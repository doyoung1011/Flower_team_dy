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
MODEL_NAME = "text-embedding-3-small"
# 반복문 일단 돌려서, 제목 뽑고, 컨텐츠 뽑으면 끄읏;....

client = OpenAI()
    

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
        name="pages/support/chat.html",
        context={})



"""
연구용입니다... 상용화는 X

"""

# ai 질문 처리 및 gpt 질문 답변 결과 출력하기
@router.post('/api/QA')
def chatgpt(
    request: Request,
    question: str = Form(...),
    session: Session = Depends(get_session)
):
    # 세션에서 로그인한 사용자 코드 확인
    user_code = request.session.get('user_code')
    if not user_code:
        return RedirectResponse(url='/auth/login', status_code=303)
        
    # 질문 앞뒤 공백 제거
    question = question.strip()
    
    # 1. 채팅방 생성 (질문 앞 20자를 채팅방 제목으로 저장)
    sql = text('''
        INSERT INTO chat_rooms (user_code, chatroom_title, chatroom_created_at)
        VALUES (:user_code, :chatroom_title, NOW())
    ''')
    session.exec(sql, params={
        'user_code': user_code,
        'chatroom_title': question[:20]
    })
    
    # 방금 생성된 채팅방의 PK(chatroom_code) 가져오기
    ai_chat_id = session.exec(text('SELECT LAST_INSERT_ID()')).scalar_one()
    
    # 2. 사용자 질문 내역 저장
    chat_msg_sql = text('''
        INSERT INTO chat_messages (chat_question, chatroom_code)
        VALUES (:chat_question, :chatroom_code)
    ''')
    session.exec(chat_msg_sql, params={
        'chat_question': question,
        'chatroom_code': ai_chat_id
    })
    
    # 방금 저장된 메시지의 PK 가져오기
    ai_chat_message_id = session.exec(text('SELECT LAST_INSERT_ID()')).scalar_one()

    # 3. DB의 FAQ 테이블에서 참고용 데이터 전체 조회해서 질문할 떄 도움을 준다.
    
    faq_rows = session.exec(text('''
        SELECT faq_title, faq_content FROM faq
    ''')).mappings().fetchall()
    
    '''
    저기 위에 까지는 전에 학습했던 코드 보고서 제작했음...
    '''
    # GPT가 읽기 편한 형태의 텍스트로 합치기
    context_text = "\n".join([f"Q: {row['faq_title']}\nA: {row['faq_content']}" for row in faq_rows])

    # 4. OpenAI API를 호출하여 FAQ 기반 AI 답변 생성
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system", 
                "content": f'''
                너는  친절한 AI 상담사야. 아래 FAQ 내용을 바탕으로 답변해줘.\n\n[참고 FAQ]\n{context_text}
                [지시사항]
                    1. 모르면 모른다고 과감하게 말한다
                    2. 사용자들은 우매하다는 것을 잊지 않는다
                    3. 한국어로 대답한다
                    4. 사용자들은 원시인이니, 최대한 풀어서 설명하는 것이 가급적 좋다
                
                [답변 구조]
                1. 공감 및 첫인사 (1~2줄)
                2. 핵심 해결 방법 및 안내 (구조화된 리스트 활용)
                3. 추가 문의 유도 및 맺음말 (1줄)
                
                [특별지시사항]
                
                사용자가 험한말을 사용하여도, 너는 절대 욕이나 험한 말을 출력하지 않는다.
                
                 
                
                '''
            },
            {"role": "user", "content": question}
        ]
    )
    ai_answer = response.choices[0].message.content

    # 5. 생성된 AI 답변을 기존 메시지 행에 업데이트
    update_sql = text('''
        UPDATE chat_messages 
        SET chat_answer = :chat_answer 
        WHERE chat_message_code = :msg_id
    ''')
    session.exec(update_sql, params={
        'chat_answer': ai_answer,
        'msg_id': ai_chat_message_id
    })
    
    # DB 변경사항 최종 반영
    session.commit()

    # 
    return templates.TemplateResponse(
    request=request,
    name="pages/support/chat.html",
    context={
        "question": question,
        "answer": ai_answer,
        "chatroom_id": ai_chat_id
    }
    )
    
    
             
             

 
    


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
    

# # 채팅방 생성함수
# def create_chatroom(
#     user_code:int,
#     chat_question:str=Form(...),
#     session: Session = Depends(get_session)
# ):
#     sql=text(
#         '''
#         insert into chat_rooms(
#             user_code,
#             chatroom_title,
#             chatroom_created_at
#         )
#         values(
#             :user_code,
#             :chatroom_title,
#             :NOW()
#         )
        
#         '''
#     )
#     result=session.exec(
#         sql,
#         params={
#             'user_code':user_code,
#             'chat_question':chat_question
#         }
#     )
    
#     session.commit()
#     # 이렇게 한 이유는 질문에 따라서 뭔가 답이 있을 것 같아서 그랬음
   
# # ai 답변하는 함수

# def ai_answer(
#     chat_question,
#     user_code:int
# ):
#     print("gpt 작동 시작 슛")
#     pass

# # 질문하고 답변 저장하기 
    


   
    
    
    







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
