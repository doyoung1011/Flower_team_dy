"""auth 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request, Depends, Form
from fastapi.templating import Jinja2Templates
from typing import Annotated

from fastapi.responses import RedirectResponse
from passlib.context import CryptContext
from sqlmodel import create_engine, Session, select, text
from database import get_session

# from DTO.UserDTO import User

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
    user_id: Annotated[str, Form()],
    password: Annotated[str, Form()],
    session: Session = Depends(get_session)
):

    sql=text('''
            SELECT
                user_code,
                user_id,
                user_nickname,
                user_pw,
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

    # 회원이 존재하지 않는 경우
    if user is None:
        return {"success": False, "message": "존재하지 않는 회원입니다."}

    # Argon2 비밀번호 검증
    pw = CryptContext(
        schemes=['argon2'],
        deprecated='auto'
    )

    # password = "flower51"

    # hashed_password = pw.hash(password)

    # print(hashed_password)

    # 비밀번호 일치 확인
    if not pw.verify(password, user["user_pw"]):
        return {"success": False, "message": "비밀번호가 올바르지 않습니다."}

    # 회원 상태 확인
    if user["user_status"] != "ACTIVE":
        return {"success": False, "message": "이용 제한된 계정입니다."}

    # 로그인 성공 시 세션 저장
    request.session.clear()
    request.session["user_code"] = user["user_code"]
    request.session["user_id"] = user["user_id"]
    request.session["user_role"] = user["user_role"]
    request.session["user_nickname"] = user["user_nickname"]

    # 로그인 성공 후 메인페이지로 이동
    return RedirectResponse(
        url="/",
        status_code=303
    )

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


# 회원가입
@router.get("/auth/terms")
def auth_terms(request: Request):

    return templates.TemplateResponse(request=request, name="pages/auth/terms.html")


@router.get("/auth/account")
def auth_account(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/account.html")


@router.get("/auth/verification")
def auth_verification(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/verification.html")


@router.get("/auth/phone")
def auth_phone(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/phone.html")


@router.get("/auth/email")
def auth_email(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/email.html")


@router.get("/auth/find-id")
def auth_find_id(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/find_id.html")


@router.get("/auth/reset-password")
def auth_reset_password(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/reset_password.html")


@router.get("/preview/terms")
def preview_terms(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/terms.html")
