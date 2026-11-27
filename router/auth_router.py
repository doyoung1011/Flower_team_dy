"""auth 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request, Depends, Form, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from typing import Annotated

from passlib.context import CryptContext
from sqlmodel import create_engine, Session, select, text
# from database import get_session
from datetime import datetime
import re

from config import DATABASE_URL


engine = create_engine(DATABASE_URL, echo=True)

def get_session():
    with Session(engine) as session :
        yield session

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))


# 로그인
@router.get("/auth/login")
def auth_login(request: Request):
    return templates.TemplateResponse(request = request, name = "pages/auth/login.html")

# 로그인 인증
@router.post("/auth/login")
def login(
    request: Request,
    user_id: Annotated[str, Form()] = "",
    password: Annotated[str, Form()] = "",
    session: Session = Depends(get_session)
):

    sql=text('''
            SELECT
                user_code,
                user_id,
                user_nickname,
                user_pw,
                user_phone,
                user_role,
                user_status
            FROM users
            WHERE user_id = :user_id
        ''')
    
    result = session.exec(
        sql,
        params={
            'user_id':user_id,
        }
    )
    
    user = result.mappings().first()

    # 아이디 입력 여부 확인
    if not user_id.strip():
        return {
            "success": False,
            "message": "아이디를 입력해 주세요."
        }

    # 비밀번호 입력 여부 확인
    if not password:
        return {
            "success": False,
            "message": "비밀번호를 입력해 주세요."
        }

    # 회원이 존재하지 않는 경우
    if user is None:
        return {
            "success": False,
            "message": "존재하지 않는 회원입니다."
        }

    # DB에서 조회한 회원의 해시 비밀번호와 입력한 비밀번호 비교
    if not pw.verify(password, user["user_pw"]):
        return {
            "success": False,
            "message": "아이디 또는 비밀번호가 올바르지 않습니다."
        }

    # 회원 상태 확인
    if user["user_status"] != "ACTIVE":
        return {
            "success": False,
            "message": "이용 제한된 계정입니다."
        }

    # 로그인 성공 시 세션 저장
    request.session.clear()
    request.session["user_code"] = user["user_code"]
    request.session["user_id"] = user["user_id"]
    request.session["user_phone"] = user["user_phone"]
    request.session["user_role"] = user["user_role"]
    request.session["user_nickname"] = user["user_nickname"]
    request.session['isLogin'] = True

    # 로그인 성공 후 메인페이지로 이동
    return {
        "success": True,
        "message": "로그인 성공",
        "redirect": "/"
    }
    # return RedirectResponse(
    #     url="/",
    #     status_code=303
    # )

# 로그아웃
@router.post("/auth/logout")
def logout(
    request: Request
):
    # 현재 로그인 세션 삭제
    request.session.clear()

    # 메인페이지로 이동
    return RedirectResponse(
        url="/",
        status_code=303
    )

# 약관 동의
@router.get("/auth/terms")
def preview_terms(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/terms.html")

# 회원가입
@router.get("/auth/account")
def auth_account(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/account.html")

# 회원가입 확인
@router.post('/auth/account')
def signup(
    request:Request,
    user_id: str = Form(),
    user_nickname: str = Form(),
    user_pw: str = Form(),
    user_pw_confirm: str = Form(),
    user_phone: str | None = Form(None),
    user_email: str | None = Form(None),
    session: Session = Depends(get_session)
):

    # 입력값 앞뒤 공백 제거
    user_id = user_id.strip()
    user_nickname = user_nickname.strip()

    # 선택 입력값 정리
    user_phone = user_phone.strip() if user_phone else None
    user_email = user_email.strip() if user_email else None

    # t1 = request.session['user_id'] = user_id
    # t2 = request.session.get('user_id', '')
    # t3 = request.session.pop('user_id', None)

    # request.session['user_phone'] = user_phone

    # print('@@@@@@@@@@@@@@@@@@@@@')
    # print(t1)
    # print(t2)
    # print(t3)
    # print('@@@@@@@@@@@@@@@@@@@@@')

    request.session['signup_user_id'] = user_id
    request.session['signup_user_nickname'] = user_nickname
    request.session['signup_user_phone'] = user_phone
    request.session['signup_user_email'] = user_email

    # 아이디 공백 검사
    if not user_id:
        return {
            'success': False,
            'message': '아이디를 입력해주세요.'
        }

    # 닉네임 공백 검사
    if not user_nickname:
        return {
            'success': False,
            'message': '닉네임을 입력해주세요.'
        }

    # 비밀번호 공백 검사
    if not user_pw:
        return {
            'success': False,
            'message': '비밀번호를 입력해주세요.'
        }
    
    # 비밀번호와 비밀번호 확인 값 비교
    if user_pw != user_pw_confirm:
        return {
            "success": False,
            "message": "비밀번호가 일치하지 않습니다."
        }

    # 아이디 중복 확인
    sql = text('''
        SELECT user_code
        FROM users
        WHERE user_id = :user_id
    ''')

    result = session.exec(
        sql,
        params={
            'user_id': user_id
        }
    ).first()

    # 이미 존재하는 아이디면 가입 중단
    if result is not None:
        return {
            'success': False,
            'message': '이미 사용 중인 아이디입니다.'
        }
    
    # 비밀번호 암호화
    hashed = pw.hash(user_pw)

    # 회원가입 정보 저장
    try:
        sql = text('''
            INSERT INTO users(
                user_id,
                user_nickname,
                user_pw,
                user_phone,
                user_email,
                user_role,
                user_status
            )
            VALUES(
                :user_id,
                :user_nickname,
                :user_pw,
                :user_phone,
                :user_email,
                :user_role,
                :user_status
            )
        ''')

        session.exec(
            sql,
            params={
                'user_id': user_id,
                'user_nickname': user_nickname,
                'user_pw': hashed,
                'user_phone': user_phone,
                'user_email': user_email,
                'user_role': 'USER',
                'user_status': 'ACTIVE'
            }
        )

        # 방금 가입한 회원의 자동 생성된 user_code 조회
        user_code = session.exec(
            text("SELECT LAST_INSERT_ID()")
        ).first()[0]

        # 회원가입 상태 이력 저장
        sql = text('''
            INSERT INTO user_status_history (
                user_code,
                history_created_at,
                history_status_before,
                history_status_after,
                history_reason
            )
            VALUES (
                :user_code,
                :today,
                :user_before,
                :user_after,
                :reason
            )
        ''')

        session.exec(
            sql,
            params={
                'user_code': user_code,
                'today': datetime.now(),
                'user_before': None,
                'user_after': 'ACTIVE',
                'reason': '회원가입'
            }
        )

        # DB에 최종 저장
        session.commit()

    # 회원가입 실패 시 DB 작업 취소
    except Exception as e:
        session.rollback()

        print("회원가입 오류:", e)

        return {
            "success": False,
            "message": "회원가입 처리 중 오류가 발생했습니다."
        }

    # 인증 단계로 이동
    return {
        'success': True,
        'message': '계정 정보가 확인되었습니다.',
        'redirect': '/auth/verification'
    }

    # 회원가입 성공 시 로그인 페이지 이동
    # return {
    #     'success': True,
    #     'message': '회원가입이 완료되었습니다.',
    #     'redirect': '/auth/login'
    # }
    # return RedirectResponse(
    #     url='/auth/login',
    #     status_code=303
    # )

# 아이디 중복 확인
@router.get("/auth/check-id")
def check_id(
    user_id: str,
    session: Session = Depends(get_session)
):
    sql = text("""
        SELECT user_code
        FROM users
        WHERE user_id = :user_id
    """)

    result = session.exec(
        sql,
        params={"user_id": user_id}
    ).first()

    if result is not None:
        return {
            "success": False,
            "message": "이미 사용 중인 아이디입니다."
        }

    return {
        "success": True,
        "message": "사용 가능한 아이디입니다."
    }

# Argon2 비밀번호 검증
pw = CryptContext(
    schemes=['argon2'],
    deprecated='auto'
)

def crypt(txt):
    return pw.hash(txt)

# hashed_password = pw.hash(password)

# print(hashed_password)


@router.get("/auth/verification")
def auth_verification(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/verification.html")

# 휴대폰 인증
@router.get("/auth/phone")
def auth_phone(request: Request):

    user_phone = request.session.pop('user_phone', None)

    return templates.TemplateResponse(request, "pages/auth/phone.html", {
        'user_phone' : user_phone
    })

# 이메일 인증
@router.get("/auth/email")
def auth_email(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/email.html")

# 아이디 찾기
@router.get("/auth/find-id")
def auth_find_id(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/find_id.html")

# 비밀번호 재설정
@router.get("/auth/reset-password")
def auth_reset_password(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/reset_password.html")
