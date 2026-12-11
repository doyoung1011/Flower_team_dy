from pathlib import Path
from fastapi import APIRouter, Request, Depends, Form, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from typing import Annotated

from passlib.context import CryptContext
from sqlmodel import create_engine, Session, select, text
from datetime import datetime
# from database import get_session

from email.message import EmailMessage
from config import GMAIL_ID, GMAIL_PW, OCTOMO_API_KEY
from config import DATABASE_URL

import smtplib
import random
import requests
import re
import json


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
                user_nickname_color,
                user_pw,
                user_email,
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

    # 탈퇴 회원 확인
    if user["user_status"] == "WITHDRAWN":
        return {
            "success": False,
            "message": "탈퇴한 계정입니다."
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
    request.session["user_email"] = user["user_email"]
    request.session["user_phone"] = user["user_phone"]
    request.session["user_role"] = user["user_role"]
    request.session["user_nickname"] = user["user_nickname"]
    
    # 색상 문자열을 리스트로 변환
    request.session["user_nickname_color"] = json.loads(
        user["user_nickname_color"] or '[]'
    )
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
    return templates.TemplateResponse(
        request=request,
        name="pages/auth/terms.html"
    )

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
    verification_method: str = Form(),
    session: Session = Depends(get_session)
):

    # 입력값 앞뒤 공백 제거
    user_id = user_id.strip()
    user_nickname = user_nickname.strip()

    # 선택 입력값 정리
    user_phone = user_phone.strip() if user_phone else None
    user_email = user_email.strip() if user_email else None

    # 이메일 형식 검사
    if user_email and not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', user_email):
        return {
            'success': False,
            'message': '이메일 주소를 확인해주세요.'
        }

    # 휴대폰 번호 형식 검사
    if user_phone and not re.fullmatch(r'010-[0-9]{4}-[0-9]{4}', user_phone):
        return {
            'success': False,
            'message': '휴대폰 번호를 확인해주세요.'
        }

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

    # 닉네임 띄어쓰기 검사
    if re.search(r'\s', user_nickname):
        return {
            'success': False,
            'message': '닉네임에는 공백을 사용할 수 없습니다.'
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

    # 실제로 인증한 연락처인지 확인한 다음에 회원가입을 진행
    verified_method = request.session.get('signup_verified_method', None)
    verified_target = request.session.get('signup_verified_target', None)

    if verification_method != verified_method:
        return {'success': False, 'message': '휴대폰 또는 이메일 인증을 완료해주세요.'}

    if verified_method == 'phone':
        if not user_phone or user_phone.replace('-', '') != verified_target:
            return {'success': False, 'message': '인증한 휴대폰번호가 일치하지 않습니다.'}

    elif verified_method == 'email':
        if not user_email or user_email.lower() != verified_target:
            return {'success': False, 'message': '인증한 이메일이 일치하지 않습니다.'}

    else:
        return {'success': False, 'message': '휴대폰 또는 이메일 인증을 완료해주세요.'}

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

    # 회원가입 성공 시 로그인 페이지 이동
    return {
        'success': True,
        'message': '회원가입이 완료되었습니다.',
        'redirect': '/auth/login'
    }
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


# 휴대폰 인증
@router.get("/auth/phone")
def auth_phone(request: Request):

    user_phone = request.session.pop('user_phone', None)

    return templates.TemplateResponse(request, "pages/auth/phone.html", {
        'user_phone' : user_phone
    })

@router.post('/auth/phone/verify')
def phone_verify(
    request: Request,
    user_phone: str = Form(),
    verification_code: str = Form()  # 추가: 화면에 표시된 인증 문자 확인
):

    # 현재 입력된 휴대폰 번호
    phone = user_phone.replace('-', '')

    # 세션에서 인증 정보 가져오기
    saved_phone = request.session.get(
        'signup_phone_target',
        None
    )

    saved_code = request.session.get(
        'signup_phone_code',
        None
    )

    # 인증 대상 확인
    if (
        saved_phone is None
        or saved_code is None
        or saved_phone != phone
        or saved_code != verification_code
    ):
        return {
            'success': False,
            'message': '인증 정보를 확인해주세요.'
        }

    # OCTOMO API 호출
    try:
        response = requests.post(
            'https://api.octoverse.kr/octomo/v1/public/message/exists',
            headers={
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                'Authorization': f'Octomo {OCTOMO_API_KEY}'
            },
            json={
                'mobileNum': saved_phone,
                'text': saved_code,
                'withinMinutes': 5
            },
            timeout=15
        )

        response.raise_for_status()

        result = response.json()

    except (requests.RequestException, ValueError):
        return {
            'success': False,
            'message': '문자 인증 확인에 실패했습니다.'
        }

    # 문자 수신 여부 확인
    if result.get('exists') is True:

        request.session['signup_verified_method'] = 'phone'
        request.session['signup_verified_target'] = saved_phone

        request.session.pop('signup_phone_code', None)

        return {
            'success': True,
            'message': '휴대폰 인증이 완료되었습니다.'
        }

    return {
        'success': False,
        'message': '인증 문자가 확인되지 않았습니다.'
    }

# 추가: OCTOMO는 사용자가 직접 문자를 보내는 방식이므로 인증 문구를 발급
@router.post('/auth/phone/send')
def phone_send(
    request: Request,
    user_phone: str = Form()
):
    if not re.fullmatch(r'010[0-9]{8}', user_phone):
        return {
            'success': False,
            'message': '휴대폰 번호 11자리를 확인해주세요.'
        }

    phone = user_phone

    temp = []
    while len(temp) < 6:
        temp.append(str(random.randint(0, 9)))
    phone_code = ''.join(temp)

    request.session['signup_phone_target'] = phone
    request.session['signup_phone_code'] = phone_code
    request.session.pop('signup_verified_method', None)
    request.session.pop('signup_verified_target', None)

    return {
        'success': True,
        'message': f'본인 휴대폰으로 1666-3538에 {phone_code} 문자를 보낸 뒤 인증번호 확인을 눌러주세요.',
        'code': phone_code
    }

# 이메일 인증
@router.get("/auth/email")
def auth_email(request: Request):

    return templates.TemplateResponse(
        request=request,
        name = "pages/auth/email.html"
    )

@router.post('/auth/email/send')
def email_send(
    request: Request,
    user_email: str = Form()
):
    # 이메일 주소 비교 형식 통일
    user_email = user_email.strip().lower()

    # 이메일 형식 검사
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', user_email):
        return {
            'success': False,
            'message': '이메일 주소를 확인해주세요.'
        }

    # 인증번호 6자리 생성
    temp = []

    while len(temp) < 6:
        temp.append(str(random.randint(0, 9)))

    email_code = ''.join(temp)

    # 이메일 메시지 생성
    msg = EmailMessage()

    msg['Subject'] = '[FLOWER] 이메일 인증번호'
    msg['From'] = GMAIL_ID
    msg['To'] = user_email

    msg.set_content(f'''
    FLOWER 회원가입 인증번호입니다.

    인증번호 : {email_code}
    ''')

    # Gmail SMTP 발송
    try:
        with smtplib.SMTP(
            'smtp.gmail.com',
            587,
            timeout=30
        ) as connection:

            connection.starttls()

            connection.login(
                user=GMAIL_ID,
                password=GMAIL_PW
            )

            connection.send_message(msg)

    except Exception as e:
        print('이메일 발송 ERROR:', e)
        return {
            'success': False,
            'message': '이메일 발송에 실패했습니다.'
        }

    # 인증번호와 이메일 저장
    request.session.pop('signup_verified_method', None)
    request.session.pop('signup_verified_target', None)

    request.session['signup_email_code'] = email_code
    request.session['signup_email_target'] = user_email

    return {
        'success': True,
        'message': '인증번호를 발송했습니다.'
    }

@router.post('/auth/email/verify')
def email_verify(
    request: Request,
    user_email: str = Form(),
    verification_code: str = Form()
):
    # 이메일 주소 비교 형식 통일
    user_email = user_email.strip().lower()

    # 세션에 저장된 정보 가져오기
    saved_code = request.session.get(
        'signup_email_code',
        None
    )

    saved_email = request.session.get(
        'signup_email_target',
        None
    )

    # 이메일과 인증번호가 모두 일치하는지 확인
    if (
        saved_code is not None
        and saved_code == verification_code
        and saved_email == user_email
    ):

        # 인증 성공 상태 저장
        request.session['signup_verified_method'] = 'email'
        request.session['signup_verified_target'] = user_email

        # 사용한 인증번호 제거
        request.session.pop('signup_email_code', None)

        return {
            'success': True,
            'message': '이메일 인증이 완료되었습니다.'
        }

    return {
        'success': False,
        'message': '인증번호가 올바르지 않습니다.'
    }

# 아이디 찾기
@router.get("/auth/find-id")
def auth_find_id(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/find_id.html")

# 아이디/비밀번호 찾기 휴대폰 인증번호 발급
@router.post('/auth/recovery/phone/send')
def recovery_phone_send(
    request: Request,
    user_phone: str = Form(),
    purpose: str = Form(),
    user_id: str = Form(''),
    session: Session = Depends(get_session)
):
    if purpose not in ('find_id', 'reset_password'):
        return {
            'success': False,
            'message': '잘못된 인증 요청입니다.'
        }

    # 기존 인증 상태 초기화
    request.session.pop('recovery_verified_method', None)
    request.session.pop('recovery_verified_target', None)
    request.session.pop('recovery_verified_user_id', None)
    request.session.pop('recovery_user_id', None)
    request.session.pop('recovery_phone_code', None)
    request.session.pop('recovery_phone_target', None)
    request.session.pop('recovery_email_target', None)
    request.session.pop('recovery_purpose', None)

    if not re.fullmatch(r'010[0-9]{8}', user_phone):
        return {
            'success': False,
            'message': '휴대폰 번호 11자리를 확인해주세요.'
        }

    phone = user_phone

    # 비밀번호 재설정 시 회원 정보 확인
    if purpose == 'reset_password':

        if not user_id.strip():
            return {
                'success': False,
                'message': '아이디를 입력해주세요.'
            }

        sql = text('''
            SELECT user_id
            FROM users
            WHERE user_id = :user_id
            AND REPLACE(user_phone, '-', '') = :phone
        ''')

        result = session.exec(
            sql,
            params={
                'user_id': user_id.strip(),
                'phone': phone
            }
        ).first()

        if result is None:
            return {
                'success': False,
                'message': '아이디와 휴대폰 번호가 일치하지 않습니다.'
            }

    temp = []

    while len(temp) < 6:
        temp.append(str(random.randint(0, 9)))

    phone_code = ''.join(temp)

    request.session['recovery_phone_target'] = phone
    request.session['recovery_phone_code'] = phone_code
    request.session['recovery_purpose'] = purpose
    request.session['recovery_user_id'] = user_id.strip()

    return {
        'success': True,
        'message': f'본인 휴대폰으로 1666-3538에 {phone_code} 문자를 보낸 뒤 인증번호 확인을 눌러주세요.',
        'code': phone_code
    }

# 아이디 찾기 휴대폰 인증 확인
@router.post('/auth/recovery/phone/verify')
def recovery_phone_verify(
    request: Request,
    user_phone: str = Form(),
    verification_code: str = Form(),
    purpose: str = Form(),
    user_id: str = Form('')
):
    if purpose not in ('find_id', 'reset_password'):
        return {
            'success': False,
            'message': '잘못된 인증 요청입니다.'
        }

    # 현재 입력된 휴대폰 번호
    phone = user_phone.replace('-', '')

    # 세션에서 인증 정보 가져오기
    saved_phone = request.session.get(
        'recovery_phone_target',
        None
    )

    saved_code = request.session.get(
        'recovery_phone_code',
        None
    )

    saved_purpose = request.session.get(
        'recovery_purpose',
        None
    )

    saved_user_id = request.session.get(
        'recovery_user_id',
        None
    )

    # 인증 대상 확인
    if (
        saved_phone is None
        or saved_code is None
        or saved_phone != phone
        or saved_code != verification_code
        or saved_purpose != purpose
    ):
        return {
            'success': False,
            'message': '인증 정보를 확인해주세요.'
        }

    # 비밀번호 재설정 대상 계정 확인
    if purpose == 'reset_password':
        if not saved_user_id or saved_user_id != user_id.strip():
            return {
                'success': False,
                'message': '인증을 요청한 아이디와 일치하지 않습니다.'
            }

    # OCTOMO API 호출
    try:
        response = requests.post(
            'https://api.octoverse.kr/octomo/v1/public/message/exists',
            headers={
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                'Authorization': f'Octomo {OCTOMO_API_KEY}'
            },
            json={
                'mobileNum': saved_phone,
                'text': saved_code,
                'withinMinutes': 5
            },
            timeout=15
        )

        response.raise_for_status()

        result = response.json()

    except (requests.RequestException, ValueError):
        return {
            'success': False,
            'message': '문자 인증 확인에 실패했습니다.'
        }

    # 문자 수신 여부 확인
    if result.get('exists') is True:

        request.session['recovery_verified_method'] = 'phone'
        request.session['recovery_verified_target'] = saved_phone
        if purpose == 'reset_password':
            request.session['recovery_verified_user_id'] = saved_user_id

        request.session.pop('recovery_phone_code', None)

        return {
            'success': True,
            'message': '휴대폰 인증이 완료되었습니다.'
        }

    return {
        'success': False,
        'message': '인증 문자가 확인되지 않았습니다.'
    }

# 아이디 찾기 이메일 인증번호 임시 저장
recovery_email_codes = {}

# 아이디 찾기 이메일 인증번호 발송
@router.post('/auth/recovery/email/send')
def recovery_email_send(
    request: Request,
    user_email: str = Form(),
    purpose: str = Form(),
    user_id: str = Form(''),
    session: Session = Depends(get_session)
):
    if purpose not in ('find_id', 'reset_password'):
        return {
            'success': False,
            'message': '잘못된 인증 요청입니다.'
        }

    # 기존 인증 상태 초기화
    request.session.pop('recovery_verified_method', None)
    request.session.pop('recovery_verified_target', None)
    request.session.pop('recovery_verified_user_id', None)
    request.session.pop('recovery_user_id', None)
    request.session.pop('recovery_phone_code', None)
    request.session.pop('recovery_phone_target', None)
    request.session.pop('recovery_email_target', None)
    request.session.pop('recovery_purpose', None)

    # 이메일 주소 비교 형식 통일
    user_email = user_email.strip().lower()

    # 이메일 형식 검사
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', user_email):
        return {
            'success': False,
            'message': '이메일 주소를 확인해주세요.'
        }

    # 비밀번호 재설정 시 회원 정보 확인
    if purpose == 'reset_password':

        if not user_id.strip():
            return {
                'success': False,
                'message': '아이디를 입력해주세요.'
            }

        sql = text('''
            SELECT user_id
            FROM users
            WHERE user_id = :user_id
            AND LOWER(user_email) = :email
        ''')

        result = session.exec(
            sql,
            params={
                'user_id': user_id.strip(),
                'email': user_email
            }
        ).first()

        if result is None:
            return {
                'success': False,
                'message': '아이디와 이메일 주소가 일치하지 않습니다.'
            }

    # 인증번호 6자리 생성
    temp = []

    while len(temp) < 6:
        temp.append(str(random.randint(0, 9)))

    email_code = ''.join(temp)

    # 인증번호 생성
    if purpose == 'find_id':
        recovery_name = '아이디 찾기'
    else:
        recovery_name = '비밀번호 재설정'

    msg = EmailMessage()

    msg['Subject'] = f'[FLOWER] {recovery_name} 인증번호'
    msg['From'] = GMAIL_ID
    msg['To'] = user_email

    msg.set_content(f'''
    FLOWER {recovery_name} 인증번호입니다.

    인증번호 : {email_code}
    ''')

    # Gmail SMTP 발송
    try:
        with smtplib.SMTP(
            'smtp.gmail.com',
            587,
            timeout=30
        ) as connection:

            connection.starttls()

            connection.login(
                user=GMAIL_ID,
                password=GMAIL_PW
            )

            connection.send_message(msg)

    except Exception as e:
        print('이메일 발송 ERROR:', e)

        return {
            'success': False,
            'message': '이메일 발송에 실패했습니다.'
        }

    # 인증 목적에 따른 저장 키 구분
    if purpose == 'reset_password':
        key = (purpose, user_email, user_id.strip())
    else:
        key = user_email

    # 인증번호 서버에 임시 저장
    recovery_email_codes[key] = {
        'code': email_code,
        'created_at': datetime.now(),
        'attempts': 0
    }

    # 인증 대상 저장
    request.session['recovery_email_target'] = user_email
    request.session['recovery_purpose'] = purpose
    request.session['recovery_user_id'] = user_id.strip()

    return {
        'success': True,
        'message': '인증번호를 발송했습니다.'
    }

# 아이디 찾기 이메일 인증 확인
@router.post('/auth/recovery/email/verify')
def recovery_email_verify(
    request: Request,
    user_email: str = Form(),
    verification_code: str = Form(),
    purpose: str = Form(),
    user_id: str = Form('')
):
    if purpose not in ('find_id', 'reset_password'):
        return {
            'success': False,
            'message': '잘못된 인증 요청입니다.'
        }

    user_email = user_email.strip().lower()

    # 세션에 저장된 인증 정보 가져오기
    saved_email = request.session.get(
        'recovery_email_target',
        None
    )

    saved_purpose = request.session.get(
        'recovery_purpose',
        None
    )

    saved_user_id = request.session.get(
        'recovery_user_id',
        None
    )

    # 인증 대상 확인
    if saved_email != user_email or saved_purpose != purpose:
        return {
            'success': False,
            'message': '인증 정보를 확인해주세요.'
        }

    # 비밀번호 재설정 대상 계정 확인
    if purpose == 'reset_password':

        if not saved_user_id or saved_user_id != user_id.strip():
            return {
                'success': False,
                'message': '인증을 요청한 아이디와 일치하지 않습니다.'
            }

        key = (purpose, user_email, saved_user_id)

    else:
        key = user_email

    # 서버에 저장된 인증번호 가져오기
    saved = recovery_email_codes.get(key)

    if saved is None:
        return {
            'success': False,
            'message': '인증번호를 다시 발급해주세요.'
        }

    # 인증번호 유효시간 확인
    elapsed = (
        datetime.now() - saved['created_at']
    ).total_seconds()

    if elapsed >= 300:
        recovery_email_codes.pop(key, None)

        return {
            'success': False,
            'message': '인증번호가 만료되었습니다.'
        }

    # 인증 실패 횟수 확인
    if saved['attempts'] >= 5:
        recovery_email_codes.pop(key, None)

        return {
            'success': False,
            'message': '인증번호를 다시 발급해주세요.'
        }

    # 인증번호 비교
    if saved['code'] != verification_code:
        saved['attempts'] += 1

        return {
            'success': False,
            'message': '인증번호가 올바르지 않습니다.'
        }

    # 이메일 인증 성공
    request.session['recovery_verified_method'] = 'email'
    request.session['recovery_verified_target'] = user_email

    if purpose == 'reset_password':
        request.session['recovery_verified_user_id'] = saved_user_id

    # 사용한 인증번호 제거
    recovery_email_codes.pop(key, None)

    return {
        'success': True,
        'message': '이메일 인증이 완료되었습니다.'
    }

# 인증 완료 후 아이디 찾기
@router.post('/auth/find-id')
def find_id(
    request: Request,
    session: Session = Depends(get_session)
):
    # 인증 정보 가져오기
    purpose = request.session.get('recovery_purpose')
    method = request.session.get('recovery_verified_method')
    target = request.session.get('recovery_verified_target')

    # 본인 인증 여부 확인
    if purpose != 'find_id' or not target:
        return {
            'success': False,
            'message': '본인 인증을 완료해주세요.'
        }

    # 휴대폰 번호로 아이디 조회
    if method == 'phone':
        sql = text('''
            SELECT user_id
            FROM users
            WHERE REPLACE(user_phone, '-', '') = :target
        ''')

    # 이메일로 아이디 조회
    elif method == 'email':
        sql = text('''
            SELECT user_id
            FROM users
            WHERE LOWER(user_email) = :target
        ''')

    else:
        return {
            'success': False,
            'message': '본인 인증을 완료해주세요.'
        }

    # SQL 실행
    result = session.exec(
        sql,
        params={
            'target': target
        }
    ).all()

    # 사용한 인증 정보 제거
    request.session.pop('recovery_purpose', None)
    request.session.pop('recovery_verified_method', None)
    request.session.pop('recovery_verified_target', None)
    request.session.pop('recovery_phone_target', None)
    request.session.pop('recovery_phone_code', None)
    request.session.pop('recovery_email_target', None)

    # 회원 정보가 없는 경우
    if not result:
        return {
            'success': False,
            'message': '일치하는 회원 정보가 없습니다.'
        }

    # 조회된 모든 아이디 반환
    user_ids = []

    for row in result:
        user_ids.append(row[0])

    return {
        'success': True,
        'user_ids': user_ids
    }

# 비밀번호 재설정
@router.get("/auth/reset-password")
def auth_reset_password(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/reset_password.html")

# 비밀번호 재설정 처리
@router.post('/auth/reset-password')
def reset_password(
    request: Request,
    new_password: str = Form(),
    new_password_confirm: str = Form(),
    session: Session = Depends(get_session)
):
    # 인증 정보 가져오기
    purpose = request.session.get('recovery_purpose')
    method = request.session.get('recovery_verified_method')
    target = request.session.get('recovery_verified_target')
    user_id = request.session.get('recovery_verified_user_id')

    # 본인 인증 여부 확인
    if (
        purpose != 'reset_password'
        or method not in ('phone', 'email')
        or not target
        or not user_id
    ):
        return {
            'success': False,
            'message': '본인 인증을 완료해주세요.'
        }

    # 비밀번호 공백 검사
    if not new_password.strip():
        return {
            'success': False,
            'message': '새 비밀번호를 입력해주세요.'
        }

    # 비밀번호 일치 여부 검사
    if new_password != new_password_confirm:
        return {
            'success': False,
            'message': '비밀번호가 일치하지 않습니다.'
        }

    # 비밀번호 변경
    try:
        # 기존 비밀번호 해싱 함수 재사용
        hashed = crypt(new_password)

        # 휴대폰 인증으로 비밀번호 변경
        if method == 'phone':
            sql = text('''
                UPDATE users
                SET user_pw = :user_pw
                WHERE user_id = :user_id
                AND REPLACE(user_phone, '-', '') = :target
            ''')

        # 이메일 인증으로 비밀번호 변경
        elif method == 'email':
            sql = text('''
                UPDATE users
                SET user_pw = :user_pw
                WHERE user_id = :user_id
                AND LOWER(user_email) = :target
            ''')

        result = session.exec(
            sql,
            params={
                'user_pw': hashed,
                'user_id': user_id,
                'target': target
            }
        )

        # 수정된 회원 수 확인
        count = result.rowcount

        if count != 1:
            session.rollback()

            return {
                'success': False,
                'message': '회원 정보를 확인할 수 없습니다.'
            }

        # DB에 최종 저장
        session.commit()

    except Exception as e:
        session.rollback()

        print('비밀번호 재설정 오류:', e)

        return {
            'success': False,
            'message': '비밀번호 변경에 실패했습니다.'
        }

    # 사용한 인증 정보 제거
    request.session.pop('recovery_purpose', None)
    request.session.pop('recovery_verified_method', None)
    request.session.pop('recovery_verified_target', None)
    request.session.pop('recovery_verified_user_id', None)
    request.session.pop('recovery_user_id', None)
    request.session.pop('recovery_phone_target', None)
    request.session.pop('recovery_phone_code', None)
    request.session.pop('recovery_email_target', None)

    return {
        'success': True,
        'message': '비밀번호가 변경되었습니다.',
        'redirect': '/auth/login'
    }



# 화석
@router.get("/auth/verification")
def auth_verification(request: Request):
    return templates.TemplateResponse(request=request, name="pages/auth/verification.html")
