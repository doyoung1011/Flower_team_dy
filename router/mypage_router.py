from pathlib import Path
from fastapi import APIRouter, Request, Depends, HTTPException, Form
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, create_engine
from sqlalchemy import text
from fastapi.responses import RedirectResponse
from config import DATABASE_URL
from config import GMAIL_ID, GMAIL_PW, OCTOMO_API_KEY
from email.message import EmailMessage
from router.auth_router import crypt, pw
import smtplib
import random
import requests
import re
import json

RAINBOW_COLORS = [
    '#dc2626',
    '#ea580c',
    '#ca8a04',
    '#16a34a',
    '#0891b2',
    '#2563eb',
    '#9333ea',
    '#db2777'
]

engine = create_engine(DATABASE_URL, echo=True)

def get_session():
    with Session(engine) as session :
        yield session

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

# 마이페이지
@router.get("/mypage")
def mypage_profile(
    request: Request,
    session: Session = Depends(get_session)
):
    user_code = request.session.get('user_code')

    if user_code is None:
        return RedirectResponse(
            url='/error/login-required',
            status_code=303
        )

    # 대시보드에는 로그인한 회원이 최근 작성한 게시글 3개만 표시함.
    recent_posts = session.execute(text('''
        SELECT board_code, board_title, board_type, board_private
        FROM board_posts
        WHERE user_code = :user_code
        ORDER BY board_created_at DESC, board_code DESC
        LIMIT 3
    '''), {'user_code': user_code}).mappings().all()

    # 최근 작성한 문의 3개 조회
    recent_tickets = session.execute(text('''
        SELECT
            support_code,
            support_title,
            support_created_at,
            support_status
        FROM support_tickets
        WHERE user_code = :user_code
        ORDER BY support_created_at DESC, support_code DESC
        LIMIT 3
    '''), {'user_code': user_code}).mappings().all()

    # 여행지 북마크 조회
    recent_travel_bookmarks = session.execute(text('''
        SELECT
            tp.place_code AS target_code,
            tp.place_title AS title,
            'place' AS bookmark_type
        FROM travel_bookmarks tb
        JOIN travel_places tp
        ON tb.place_code = tp.place_code
        WHERE tb.user_code = :user_code
        AND tp.place_private = 0
        ORDER BY tb.travel_bookmark_code DESC
        LIMIT 3
    '''), {'user_code': user_code}).mappings().all()

    # 게시글 북마크 조회
    recent_board_bookmarks = session.execute(text('''
        SELECT
            bp.board_code AS target_code,
            bp.board_title AS title,
            bp.board_type AS bookmark_type
        FROM board_bookmarks bb
        JOIN board_posts bp
        ON bb.board_code = bp.board_code
        WHERE bb.user_code = :user_code
        AND bp.board_private = 0
        ORDER BY bb.bookmark_code DESC
        LIMIT 3
    '''), {'user_code': user_code}).mappings().all()

    # 최근 여행계획 조회
    recent_plans = session.execute(text('''
        SELECT
            plan_code,
            plan_title,
            plan_is_completed,
            plan_is_modified,
            plan_created_at
        FROM travel_plans
        WHERE user_code = :user_code
        ORDER BY plan_created_at DESC, plan_code DESC
        LIMIT 3
    '''), {'user_code': user_code}).mappings().all()

    # 최근 추천 및 변경 이력 조회
    recent_histories = session.execute(text('''
        SELECT
            tph.plan_history_code,
            tph.plan_code,
            tp.plan_title,
            tph.history_version,
            tph.history_type,
            tph.history_created_at
        FROM travel_plan_history tph
        JOIN travel_plans tp
        ON tph.plan_code = tp.plan_code
        WHERE tph.user_code = :user_code
        AND tp.user_code = :user_code
        ORDER BY
            tph.history_created_at DESC,
            tph.plan_history_code DESC
        LIMIT 3
    '''), {'user_code': user_code}).mappings().all()

    # 북마크 목록 통합
    recent_bookmarks = []

    for row in recent_travel_bookmarks:
        recent_bookmarks.append(row)

    for row in recent_board_bookmarks:
        recent_bookmarks.append(row)

    # 제목순 정렬
    recent_bookmarks.sort(key=lambda row: row['title'])

    # 최대 3개 표시
    recent_bookmarks = recent_bookmarks[:3]

    # 로그인한 회원의 연락처 가져오기
    email = request.session.get('user_email')
    phone = request.session.get('user_phone')

    # 연락처 미등록 시 기본값
    id_result = 'NULL'
    phone_result = 'NULL'

    # 이메일 마스킹
    if email:
        email_id = email.split('@')[0]
        email_domain = email.split('@')[1]

        id_masking = ''

        if len(email_id) > 3:
            for i in range(len(email_id[3:])):
                id_masking += '*'

            id_result = f'{email_id[:3]}{id_masking}@{email_domain}'

        else:
            for i in range(len(email_id)):
                id_masking += '*'

            id_result = f'{id_masking}@{email_domain}'

    # 휴대폰 번호 마스킹
    if phone:
        phone_1 = phone.split('-')[0]
        phone_2 = phone.split('-')[1]
        phone_3 = phone.split('-')[2]

        phone_masking = ''

        for i in range(len(phone_2)):
            phone_masking += '*'

        phone_result = f'{phone_1}-{phone_masking}-{phone_3}'

    # 닉네임 색상 구성
    nickname = request.session.get('user_nickname', '')
    colors = request.session.get('user_nickname_color', [])

    nickname_result = []

    for i in range(len(nickname)):
        color = ''

        if len(colors) == 1:
            color = colors[0]

        elif i < len(colors):
            color = colors[i]

        nickname_result.append({
            'character': nickname[i],
            'color': color
        })

    return templates.TemplateResponse(
        request=request,
        name='pages/mypage/profile.html',
        context={
            'recent_posts': recent_posts,
            'recent_tickets': recent_tickets,
            'recent_bookmarks': recent_bookmarks,
            'recent_plans': recent_plans,
            'recent_histories': recent_histories,
            'id_result': id_result,
            'phone_result': phone_result,
            'nickname_result': nickname_result
        }
    )

# 랜덤 닉네임 생성
@router.post('/mypage/nickname/random')
def mypage_random_nickname(request: Request):

    user_code = request.session.get('user_code')

    if user_code is None:
        return {
            'success': False,
            'message': '로그인이 필요합니다.'
        }

    # 닉네임 생성에 사용할 문자 배열
    numbers = list(
        '0123456789'
    )

    english = list(
        'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        'abcdefghijklmnopqrstuvwxyz'
    )

    korean = []

    etc = list(
        '¹®ÀÚ ±úÁü Å×½ºÆ®'
        '畂桳栠摩琠敨映捡獴'
    )

    # 모든 현대 한글 조합 추가
    # for i in range(0xAC00, 0xD7A4):
    #     korean.append(chr(i))

    # KS X 1001 완성형 한글 2,350자 추가
    for i in range(0xB0, 0xC9):
        for j in range(0xA1, 0xFF):
            korean.append(bytes([i, j]).decode('euc-kr'))

    # 문자 종류 배열
    characters = [english, numbers, korean, etc]

    # 랜덤 닉네임 길이
    nickname_length = random.randint(4, 10)

    nickname = ''

    # 랜덤 문자 추출
    for i in range(nickname_length):

        # 문자 종류 무작위 선택
        character_type = random.randint(0, len(characters) - 1)
        selected = characters[character_type]

        # 선택된 문자 종류에서 무작위 추출
        index = random.randint(0, len(selected) - 1)
        nickname += selected[index]

    return {
        'success': True,
        'nickname': nickname
    }

# 랜덤 닉네임 색상 생성
@router.post('/mypage/nickname/color')
def mypage_nickname_color(
    request: Request,
    nickname: str = Form(),
    color_type: str = Form()
):
    user_code = request.session.get('user_code')

    if user_code is None:
        return {
            'success': False,
            'message': '로그인이 필요합니다.'
        }

    if not nickname.strip() or len(nickname) > 50:
        return {
            'success': False,
            'message': '닉네임을 확인해주세요.'
        }

    # 무지개 색상 배열
    rainbow_colors = RAINBOW_COLORS

    # 닉네임 색상
    nickname_colors = []

    # 랜덤 단일 색상
    if color_type == 'random':
        hex_values = '0123456789abcdef'
        random_color = '#'

        for i in range(6):
            random_color += random.choice(hex_values)

        nickname_colors.append(random_color)

    # 글자별 랜덤 색상
    elif color_type == 'rainbow':
        for i in range(len(nickname)):
            index = random.randint(0, len(rainbow_colors) - 1)
            nickname_colors.append(rainbow_colors[index])

    else:
        return {
            'success': False,
            'message': '잘못된 색상 유형입니다.'
        }

    return {
        'success': True,
        'colors': nickname_colors
    }

# 인증 어쩌고 저쩌고
@router.get("/mypage/verify")
def mypage_verify(request: Request):

    # 이전 인증 상태 초기화
    request.session.pop('mypage_password_verified', None)
    request.session.pop('mypage_verified', None)

    # 이전 인증 정보 초기화
    request.session.pop('mypage_phone_code', None)
    request.session.pop('mypage_phone_target', None)
    request.session.pop('mypage_email_code', None)
    request.session.pop('mypage_email_target', None)

    return templates.TemplateResponse(
        request=request,
        name="pages/mypage/verify.html"
    )

# 회원정보 수정 전 비밀번호 확인
@router.post("/mypage/verify/password")
def mypage_password_verify(
    request: Request,
    password: str = Form(),
    session: Session = Depends(get_session)
):
    user_code = request.session.get('user_code')

    sql = text (
        '''
        SELECT user_pw
        FROM users
        WHERE user_code = :user_code
        '''
    )

    user = session.execute(
        sql,
        {'user_code': user_code}
    ).mappings().first()

    # 회원정보 확인
    if user is None:
        return {
            'success': False,
            'message': '회원정보를 찾을 수 없습니다.'
        }

    # 현재 비밀번호 확인
    if not pw.verify(password, user['user_pw']):
        return {
            'success': False,
            'message': '비밀번호가 올바르지 않습니다.'
        }

    # 비밀번호 확인 완료
    request.session['mypage_password_verified'] = True

    return {
        'success': True,
        'message': '비밀번호가 확인되었습니다.',
        'redirect': '/mypage/edit'
    }

# 휴대폰 인증
@router.post('/mypage/phone/send')
def mypage_phone_send(
    request: Request,
    user_phone: str = Form(),
    session: Session = Depends(get_session)
):
    
    if not re.fullmatch(r'010-[0-9]{4}-[0-9]{4}', user_phone):
        return {
            'success': False,
            'message': '휴대폰 번호를 확인해주세요.'
        }

    # 전화번호에 - 붙이기
    phone = user_phone.replace('-', '')

    # 기존 회원 휴대폰번호 조회
    user_code = request.session.get('user_code')

    sql = text('''
        SELECT user_phone
        FROM users
        WHERE user_code = :user_code
    ''')

    user = session.execute(
        sql,
        {'user_code': user_code}
    ).mappings().first()

    if user is None or phone != (user['user_phone'] or '').replace('-', ''):
        return {
            'success': False,
            'message': '기존 휴대폰번호와 일치하지 않습니다.'
        }

    request.session.pop('mypage_verified', None)

    temp = []

    while len(temp) < 6:
        temp.append(str(random.randint(0, 9)))
    phone_code = ''.join(temp)

    request.session['mypage_phone_target'] = phone
    request.session['mypage_phone_code'] = phone_code

    return {
        'success': True,
        'message': f'본인 휴대폰으로 1666-3538에 {phone_code} 문자를 보낸 뒤 인증번호 확인을 눌러주세요.',
        'code': phone_code
    }

# 휴대폰 인증 확인
@router.post('/mypage/phone/verify')
def mypage_phone_verify(
    request: Request,
    user_phone: str = Form(),
    verification_code: str = Form()
):
    phone = user_phone.replace('-', '')
    saved_phone = request.session.get('mypage_phone_target', None)
    saved_code = request.session.get('mypage_phone_code', None)

    if (
        saved_phone is None
        or saved_code is None
        or saved_phone != phone
        or saved_code != verification_code
    ):
        return {'success': False, 'message': '인증 정보를 확인해주세요.'}

    try:
        response = requests.post(
            'https://api.octoverse.kr/octomo/v1/public/message/exists',
            headers={
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                'Authorization': f'Octomo {OCTOMO_API_KEY}'
            },
            json={'mobileNum': saved_phone, 'text': saved_code, 'withinMinutes': 5},
            timeout=15
        )
        response.raise_for_status()
        result = response.json()

    except (requests.RequestException, ValueError):
        return {'success': False, 'message': '문자 인증 확인에 실패했습니다.'}

    if result.get('exists') is True:
        request.session.pop('mypage_phone_code', None)
        request.session['mypage_verified'] = True
        return {'success': True, 'message': '휴대폰 인증이 완료되었습니다.'}
    
    return {'success': False, 'message': '인증 문자가 확인되지 않았습니다.'}

# 이메일 인증
@router.post('/mypage/email/send')
def mypage_email_send(
    request: Request,
    user_email: str = Form(),
    session: Session = Depends(get_session)
):
    user_email = user_email.strip().lower()

    # 기존 회원 이메일 조회
    user_code = request.session.get('user_code')

    sql = text('''
        SELECT user_email
        FROM users
        WHERE user_code = :user_code
    ''')

    user = session.execute(
        sql,
        {'user_code': user_code}
    ).mappings().first()

    if user is None or not user['user_email'] or user_email != user['user_email'].strip().lower():
        return {
            'success': False,
            'message': '기존 이메일과 일치하지 않습니다.'
        }

    request.session.pop('mypage_verified', None)

    temp = []

    while len(temp) < 6:
        temp.append(str(random.randint(0, 9)))
    email_code = ''.join(temp)

    msg = EmailMessage()
    msg['Subject'] = '[FLOWER] 이메일 인증번호'
    msg['From'] = GMAIL_ID
    msg['To'] = user_email
    msg.set_content(f'''
    FLOWER 회원정보 수정 인증번호입니다.

    인증번호 : {email_code}
    ''')

    try:
        with smtplib.SMTP('smtp.gmail.com', 587, timeout=30) as connection:
            connection.starttls()
            connection.login(user=GMAIL_ID, password=GMAIL_PW)
            connection.send_message(msg)

    except Exception as e:
        print('이메일 발송 ERROR:', e)
        return {'success': False, 'message': '이메일 발송에 실패했습니다.'}

    request.session['mypage_email_code'] = email_code
    request.session['mypage_email_target'] = user_email
    return {'success': True, 'message': '인증번호를 발송했습니다.'}

# 이메일 인증 확인
@router.post('/mypage/email/verify')
def mypage_email_verify(
    request: Request,
    user_email: str = Form(),
    verification_code: str = Form()
):
    user_email = user_email.strip().lower()
    saved_code = request.session.get('mypage_email_code', None)
    saved_email = request.session.get('mypage_email_target', None)

    if (
        saved_code is not None
        and saved_code == verification_code
        and saved_email == user_email
    ):
        request.session.pop('mypage_email_code', None)
        request.session['mypage_verified'] = True
        return {'success': True, 'message': '이메일 인증이 완료되었습니다.'}
    
    return {'success': False, 'message': '인증번호가 올바르지 않습니다.'}

# 회원정보 수정
@router.get("/mypage/edit")
def mypage_edit(
    request: Request,
    session: Session = Depends(get_session)
):
    # 인증 우회 차단
    if not request.session.get('mypage_password_verified'):
        return RedirectResponse(
            url='/mypage/verify',
            status_code=303
        )

    # 로그인한 회원의 고유번호
    user_code = request.session.get('user_code')

    # 로그인한 회원의 정보를 조회하는 SQL문
    sql = text('''
        SELECT
            user_id,
            user_nickname,
            user_nickname_color,
            user_email,
            user_phone
        FROM users
        WHERE user_code = :user_code
    ''')

    # 세션에 저장된 회원 고유번호로 회원정보 조회
    user = session.execute(
        sql,
        {'user_code': user_code}
    ).mappings().first()

    # 조회된 회원정보가 없으면 로그인 필요 오류 페이지로 이동
    if user is None:
        return RedirectResponse(
            url='/error/login-required',
            status_code=303
        )

    # 조회한 회원정보를 회원정보 수정 페이지에 전달
    return templates.TemplateResponse(
        request=request,
        name='pages/mypage/edit.html',
        context={'user': user}
    )

# 회원정보 수정 저장
@router.post("/mypage/edit")
def mypage_edit_save(
    request: Request,
    nickname: str = Form(),
    profile_email: str = Form(),
    profile_phone: str = Form(),
    profile_password: str = Form(''),
    profile_password_confirm: str = Form(''),
    nickname_color: str = Form('[]'),
    session: Session = Depends(get_session)
):

    # 인증 우회 차단
    if not request.session.get('mypage_password_verified'):
        return {
            'success': False,
            'message': '현재 비밀번호 확인이 필요합니다.'
        }
    
    # 로그인한 회원의 고유번호
    user_code = request.session.get('user_code')

    # 기존 회원정보 조회
    sql_user = text('''
        SELECT
            user_email,
            user_phone
        FROM users
        WHERE user_code = :user_code
    ''')

    # 로그인한 회원의 정보를 조회
    user = session.execute(
        sql_user,
        {'user_code': user_code}
    ).mappings().first()

    # 회원정보가 없는 경우
    if user is None:
        return RedirectResponse(
            url='/error/login-required',
            status_code=303
        )

    # 닉네임 앞뒤 공백 제거
    nickname = nickname.strip()

    # 닉네임 공백 검사
    if not nickname:
        return {
            'success': False,
            'message': '닉네임을 입력해주세요.'
        }

    # 닉네임 띄어쓰기 검사
    if re.search(r'\s', nickname):
        return {
            'success': False,
            'message': '닉네임에는 공백을 사용할 수 없습니다.'
        }

    # 닉네임 색상 검사
    try:
        nickname_colors = json.loads(nickname_color)

    except ValueError:
        return {
            'success': False,
            'message': '잘못된 닉네임 색상입니다.'
        }

    # 닉네임 색상 값이 리스트 형태인지 확인
    if type(nickname_colors) != list:
        return {
            'success': False,
            'message': '잘못된 닉네임 색상입니다.'
        }

    # 색상 개수가 0개, 1개 또는 닉네임 글자 수와 같은지 확인
    if len(nickname_colors) not in (0, 1, len(nickname)):
        return {
            'success': False,
            'message': '닉네임 색상 개수가 맞지 않습니다.'
        }

    # 전달받은 색상이 사용 가능한 닉네임 색상인지 확인
    for color in nickname_colors:
        if type(color) != str:
            return {
                'success': False,
                'message': '잘못된 닉네임 색상입니다.'
            }

        if len(color) not in (7, 9) or color[0] != '#':
            return {
                'success': False,
                'message': '잘못된 닉네임 색상입니다.'
            }

        hex_values = '0123456789abcdefABCDEF'

        for character in color[1:]:
            if character not in hex_values:
                return {
                    'success': False,
                    'message': '잘못된 닉네임 색상입니다.'
                }

    # DB 저장용 색상 데이터
    if nickname_colors:
        nickname_color = json.dumps(nickname_colors)
    else:
        nickname_color = None

    # 이메일 형식 검사
    if profile_email and not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', profile_email):
        return {
            'success': False,
            'message': '이메일 주소를 확인해주세요.'
        }

    # 휴대폰 번호 형식 검사
    if profile_phone and profile_phone != user['user_phone']:
        if not re.fullmatch(r'010-[0-9]{4}-[0-9]{4}', profile_phone):
            return {
                'success': False,
                'message': '휴대폰 번호를 확인해주세요.'
            }

    # 비밀번호 확인
    if profile_password != profile_password_confirm:
        return {
            'success': False,
            'message': '비밀번호가 일치하지 않습니다.'
        }

    email_changed = (
        profile_email.strip().lower()
        != (user['user_email'] or '').strip().lower()
    )

    phone_changed = (
        profile_phone.replace('-', '')
        != (user['user_phone'] or '').replace('-', '')
    )

    password_changed = profile_password != ''

    # 중요 정보 변경 여부
    sensitive_changed = (
        email_changed
        or phone_changed
        or password_changed
    )

    if sensitive_changed:
        if not request.session.get('mypage_verified'):
            return {
                'success': False,
                'verification_required': True,
                'message': '본인 인증이 필요합니다.'
            }

    # 회원정보 수정
    sql = text('''
        UPDATE users
        SET
            user_nickname = :user_nickname,
            user_nickname_color = :user_nickname_color,
            user_email = :user_email,
            user_phone = :user_phone
        WHERE user_code = :user_code
    ''')

    session.execute(
        sql,
        {
            'user_nickname': nickname,
            'user_nickname_color': nickname_color,
            'user_email': profile_email,
            'user_phone': profile_phone,
            'user_code': user_code
        }
    )

    # 새 비밀번호가 입력된 경우에만 변경
    if profile_password:
        hashed = crypt(profile_password)

        sql_pw = text(
        '''
            UPDATE users
            SET user_pw = :user_pw
            WHERE user_code = :user_code
        '''
        )

        session.execute(
            sql_pw,
            {
                'user_pw': hashed,
                'user_code': user_code
            }
        )

    # DB 저장
    session.commit()

    # 인증 상태 초기화
    request.session.pop('mypage_verified', None)
    request.session.pop('mypage_password_verified', None)

    # 이전 인증 정보 초기화
    request.session.pop('mypage_phone_code', None)
    request.session.pop('mypage_phone_target', None)
    request.session.pop('mypage_email_code', None)
    request.session.pop('mypage_email_target', None)

    # 로그인 세션 정보 갱신
    request.session['user_nickname'] = nickname
    request.session['user_nickname_color'] = nickname_colors
    request.session['user_email'] = profile_email
    request.session['user_phone'] = profile_phone

    # 회원정보 수정 완료
    return {
        'success': True,
        'message': '회원정보가 수정되었습니다.',
        'redirect': '/mypage'
    }

# 회원 탈퇴
@router.post('/mypage/withdraw')
def mypage_withdraw(
    request: Request,
    password: str = Form(),
    session: Session = Depends(get_session)
):

    # 로그인한 회원의 고유번호
    user_code = request.session.get('user_code')

    try:
        # 현재 회원정보 조회
        sql = text('''
            SELECT user_pw, user_status
            FROM users
            WHERE user_code = :user_code
            FOR UPDATE
        ''')

        user = session.execute(
            sql,
            {'user_code': user_code}
        ).mappings().first()

        # 회원정보 확인
        if user is None:
            return {
                'success': False,
                'message': '회원정보를 찾을 수 없습니다.'
            }

        # 현재 회원 상태 확인
        if user['user_status'] != 'ACTIVE':
            return {
                'success': False,
                'message': '탈퇴할 수 없는 계정입니다.'
            }

        # 현재 비밀번호 확인
        if not pw.verify(password, user['user_pw']):
            return {
                'success': False,
                'message': '비밀번호가 올바르지 않습니다.'
            }

        # 회원 상태를 탈퇴로 변경
        sql = text('''
            UPDATE users
            SET user_status = 'WITHDRAWN'
            WHERE user_code = :user_code
            AND user_status = 'ACTIVE'
        ''')

        result = session.execute(
            sql,
            {'user_code': user_code}
        )

        # 상태 변경 성공 여부 확인
        if result.rowcount != 1:
            session.rollback()

            return {
                'success': False,
                'message': '회원 탈퇴에 실패했습니다.'
            }

        # 회원 탈퇴 이력 저장
        sql = text('''
            INSERT INTO user_status_history (
                user_code,
                history_status_before,
                history_status_after,
                history_reason
            )
            VALUES (
                :user_code,
                'ACTIVE',
                'WITHDRAWN',
                '회원 탈퇴'
            )
        ''')

        session.execute(
            sql,
            {'user_code': user_code}
        )

        # DB 저장
        session.commit()

    except Exception as e:
        session.rollback()

        print('회원 탈퇴 오류:', e)

        return {
            'success': False,
            'message': '회원 탈퇴 처리에 실패했습니다.'
        }

    # 로그인 세션 초기화
    request.session.clear()

    return {
        'success': True,
        'message': '회원 탈퇴가 완료되었습니다.',
        'redirect': '/'
    }

# 내 여행계획 조회
@router.get("/mypage/plans")
def mypage_plans(
    request: Request,
    query: str = '',
    plan_status: str = '',
    sort: str = 'newest',
    session: Session = Depends(get_session)
):
    # 로그인한 회원의 고유번호
    user_code = request.session.get('user_code')

    if user_code is None:
        return RedirectResponse(
            url='/error/login-required',
            status_code=303
        )

    # 검색어 앞뒤 공백 제거
    query = query.strip()

    # 여행 상태 구분
    if plan_status not in ('', '0', '1'):
        plan_status = ''

    # 정렬 방식
    if sort == 'oldest':
        order_by = 'tp.plan_created_at ASC, tp.plan_code ASC'

    # 시작일이 빠른 순서대로 정렬하되 시작일이 비어있으면 뒤로 보냄
    elif sort == 'start':
        order_by = '''
            start_date IS NULL,
            start_date ASC,
            tp.plan_code ASC
        '''

    else:
        sort = 'newest'
        order_by = 'tp.plan_created_at DESC, tp.plan_code DESC'

    # 내 여행계획 조회
    sql = text(f'''
        SELECT
            tp.plan_code,
            tp.plan_title,
            tp.plan_is_completed,
            tp.plan_is_modified,
            tp.plan_created_at,
            MIN(ts.schedule_start_time) AS start_date,
            MAX(ts.schedule_end_time) AS end_date

        FROM travel_plans tp

        LEFT JOIN travel_schedules ts
        ON tp.plan_code = ts.plan_code

        WHERE tp.user_code = :user_code
        AND tp.plan_title LIKE :query
        AND (
            :plan_status = ''
            OR tp.plan_is_completed = :plan_status
        )

        GROUP BY
            tp.plan_code,
            tp.plan_title,
            tp.plan_is_completed,
            tp.plan_is_modified,
            tp.plan_created_at

        ORDER BY {order_by}
    ''')

    plans = session.execute(
        sql,
        {
            'user_code': user_code,
            'query': '%' + query + '%',
            'plan_status': plan_status
        }
    ).mappings().all()

    return templates.TemplateResponse(
        request=request,
        name='pages/mypage/plans.html',
        context={
            'plans': plans,
            'query': query,
            'plan_status': plan_status,
            'sort': sort
        }
    )

# 내 여행계획 상세 조회
@router.get("/mypage/plans/detail")
def mypage_plan_detail(
    request: Request,
    plan_code: int = 0,
    schedule_code: int = 0,
    session: Session = Depends(get_session)
):
    # 로그인한 회원의 고유번호
    user_code = request.session.get('user_code')

    if user_code is None:
        return RedirectResponse(
            url='/error/login-required',
            status_code=303
        )

    # 선택한 여행계획 조회
    sql = text('''
        SELECT
            plan_code,
            plan_title,
            plan_created_at,
            plan_is_completed,
            plan_is_modified
        FROM travel_plans
        WHERE user_code = :user_code
        AND plan_code = :plan_code
    ''')

    selected_plan = session.execute(
        sql,
        {
            'user_code': user_code,
            'plan_code': plan_code
        }
    ).mappings().first()

    # 여행계획이 존재하지 않는 경우
    if selected_plan is None:
        return RedirectResponse(
            url='/mypage/plans',
            status_code=303
        )

    # 여행 일정 조회
    sql = text('''
        SELECT *
        FROM travel_schedules
        WHERE plan_code = :plan_code
        ORDER BY schedule_day ASC, schedule_order ASC
    ''')

    schedules = session.execute(
        sql,
        {'plan_code': plan_code}
    ).mappings().all()

    # 수정할 여행 일정 선택
    selected_schedule = None

    for schedule in schedules:
        if schedule['schedule_code'] == schedule_code:
            selected_schedule = schedule
            break

    return templates.TemplateResponse(
        request=request,
        name="pages/mypage/plan_detail.html",
        context={
            'selected_plan': selected_plan,
            'schedules': schedules,
            'selected_schedule': selected_schedule
        }
    )

# 여행계획 변경 이력용 데이터 조회
def get_plan_snapshot(session, plan_code):
    plan = session.execute(
        text('''
            SELECT *
            FROM travel_plans
            WHERE plan_code = :plan_code
        '''),
        {'plan_code': plan_code}
    ).mappings().first()

    schedules = session.execute(
        text('''
            SELECT *
            FROM travel_schedules
            WHERE plan_code = :plan_code
            ORDER BY schedule_day ASC, schedule_order ASC
        '''),
        {'plan_code': plan_code}
    ).mappings().all()

    schedule_list = []

    for schedule in schedules:
        schedule_list.append(dict(schedule))

    return {
        'plan': dict(plan),
        'schedules': schedule_list
    }

# 내 여행계획 직접 수정
@router.post('/mypage/plans/edit')
def mypage_plan_edit(
    request: Request,
    plan_code: int = Form(),
    plan_title: str = Form(),
    schedule_code: int = Form(0),
    schedule_title: str = Form(''),
    schedule_content: str = Form(''),
    schedule_start_time: str = Form(''),
    schedule_end_time: str = Form(''),
    schedule_budget: str = Form(''),
    schedule_transport: str = Form(''),
    schedule_companions: str = Form(''),
    schedule_has_accommodation: str = Form(''),
    session: Session = Depends(get_session)
):
    # 로그인한 회원의 고유번호
    user_code = request.session.get('user_code')

    if user_code is None:
        return {
            'success': False,
            'message': '로그인이 필요합니다.'
        }

    plan_title = plan_title.strip()

    if not plan_title or len(plan_title) > 200:
        return {
            'success': False,
            'message': '여행계획 제목을 확인해주세요.'
        }

    try:
        # 본인의 여행계획 확인
        plan = session.execute(
            text('''
                SELECT plan_code
                FROM travel_plans
                WHERE plan_code = :plan_code
                AND user_code = :user_code
                FOR UPDATE
            '''),
            {
                'plan_code': plan_code,
                'user_code': user_code
            }
        ).mappings().first()

        if plan is None:
            return {
                'success': False,
                'message': '수정할 수 없는 여행계획입니다.'
            }

        # 변경 전 데이터 조회
        before_data = get_plan_snapshot(session, plan_code)

        # 수정할 일정 확인
        if schedule_code != 0:
            selected_schedule = None

            for schedule in before_data['schedules']:
                if schedule['schedule_code'] == schedule_code:
                    selected_schedule = schedule
                    break

            if selected_schedule is None:
                return {
                    'success': False,
                    'message': '수정할 수 없는 여행 일정입니다.'
                }

            if not schedule_title.strip():
                return {
                    'success': False,
                    'message': '일정 제목을 입력해주세요.'
                }

        # 여행계획 제목 수정
        session.execute(
            text('''
                UPDATE travel_plans
                SET plan_title = :plan_title
                WHERE plan_code = :plan_code
                AND user_code = :user_code
            '''),
            {
                'plan_title': plan_title,
                'plan_code': plan_code,
                'user_code': user_code
            }
        )

        # 선택한 여행 일정 수정
        if schedule_code != 0:
            session.execute(
                text('''
                    UPDATE travel_schedules
                    SET
                        schedule_title = :schedule_title,
                        schedule_content = :schedule_content,
                        schedule_start_time = :schedule_start_time,
                        schedule_end_time = :schedule_end_time,
                        schedule_budget = :schedule_budget,
                        schedule_transport = :schedule_transport,
                        schedule_companions = :schedule_companions,
                        schedule_has_accommodation = :schedule_has_accommodation
                    WHERE plan_code = :plan_code
                    AND schedule_code = :schedule_code
                '''),
                {
                    'schedule_title': schedule_title.strip(),
                    'schedule_content': schedule_content or None,
                    'schedule_start_time': schedule_start_time.replace('T', ' ') or None,
                    'schedule_end_time': schedule_end_time.replace('T', ' ') or None,
                    'schedule_budget': schedule_budget or None,
                    'schedule_transport': schedule_transport or None,
                    'schedule_companions': schedule_companions or None,
                    'schedule_has_accommodation': schedule_has_accommodation or None,
                    'plan_code': plan_code,
                    'schedule_code': schedule_code
                }
            )

        # 변경 후 데이터 조회
        after_data = get_plan_snapshot(session, plan_code)

        if before_data == after_data:
            session.rollback()

            return {
                'success': False,
                'message': '변경된 내용이 없습니다.'
            }

        # 계획 변경 여부 갱신
        session.execute(
            text('''
                UPDATE travel_plans
                SET plan_is_modified = 1
                WHERE plan_code = :plan_code
                AND user_code = :user_code
            '''),
            {
                'plan_code': plan_code,
                'user_code': user_code
            }
        )

        # 최종 변경 후 데이터 조회
        after_data = get_plan_snapshot(session, plan_code)

        # 마지막 변경 이력 버전 조회
        last_history = session.execute(
            text('''
                SELECT history_version
                FROM travel_plan_history
                WHERE plan_code = :plan_code
                ORDER BY history_version DESC
                LIMIT 1
            '''),
            {'plan_code': plan_code}
        ).mappings().first()

        next_version = 1

        if last_history is not None:
            next_version = last_history['history_version'] + 1

        # 변경 이력 저장
        session.execute(
            text('''
                INSERT INTO travel_plan_history (
                    plan_code,
                    user_code,
                    history_version,
                    history_before,
                    history_after,
                    history_type
                )
                VALUES (
                    :plan_code,
                    :user_code,
                    :history_version,
                    :history_before,
                    :history_after,
                    'USER_EDIT'
                )
            '''),
            {
                'plan_code': plan_code,
                'user_code': user_code,
                'history_version': next_version,
                'history_before': json.dumps(
                    before_data,
                    ensure_ascii=False,
                    default=str
                ),
                'history_after': json.dumps(
                    after_data,
                    ensure_ascii=False,
                    default=str
                )
            }
        )

        session.commit()

    except Exception as e:
        session.rollback()

        print('여행계획 수정 오류:', e)

        return {
            'success': False,
            'message': '여행계획 수정에 실패했습니다.'
        }

    return {
        'success': True,
        'message': '여행계획이 수정되었습니다.'
    }

# 여행 완료 처리
@router.post('/mypage/plans/complete')
def mypage_plan_complete(
    request: Request,
    plan_code: int = Form(),
    session: Session = Depends(get_session)
):
    # 로그인한 회원의 고유번호
    user_code = request.session.get('user_code')

    if user_code is None:
        return {
            'success': False,
            'message': '로그인이 필요합니다.'
        }

    try:
        sql = text('''
            UPDATE travel_plans
            SET plan_is_completed = 1
            WHERE plan_code = :plan_code
            AND user_code = :user_code
            AND plan_is_completed = 0
        ''')

        result = session.execute(
            sql,
            {
                'plan_code': plan_code,
                'user_code': user_code
            }
        )

        count = result.rowcount

        if count != 1:
            session.rollback()

            return {
                'success': False,
                'message': '처리할 수 없는 여행계획입니다.'
            }

        session.commit()

    except Exception as e:
        session.rollback()

        print('여행 완료 처리 오류:', e)

        return {
            'success': False,
            'message': '여행 완료 처리에 실패했습니다.'
        }

    return {
        'success': True,
        'message': '여행이 완료 처리되었습니다.'
    }

# 내 여행계획 삭제
@router.post('/mypage/plans/delete')
def mypage_plan_delete(
    request: Request,
    plan_code: int = Form(),
    session: Session = Depends(get_session)
):
    # 로그인한 회원의 고유번호
    user_code = request.session.get('user_code')

    if user_code is None:
        return {
            'success': False,
            'message': '로그인이 필요합니다.'
        }

    try:
        # 본인의 여행계획인지 확인
        sql = text('''
            SELECT plan_code
            FROM travel_plans
            WHERE plan_code = :plan_code
            AND user_code = :user_code
        ''')

        plan = session.execute(
            sql,
            {
                'plan_code': plan_code,
                'user_code': user_code
            }
        ).mappings().first()

        if plan is None:
            return {
                'success': False,
                'message': '삭제할 수 없는 여행계획입니다.'
            }

        # 여행계획을 참조하는 게시글 확인
        sql = text('''
            SELECT board_code
            FROM board_posts
            WHERE plan_code = :plan_code
        ''')

        post = session.execute(
            sql,
            {'plan_code': plan_code}
        ).mappings().first()

        if post is not None:
            return {
                'success': False,
                'message': '게시글에서 사용 중인 여행계획은 삭제할 수 없습니다.'
            }

        # 여행 일정 삭제
        session.execute(
            text('''
                DELETE FROM travel_schedules
                WHERE plan_code = :plan_code
            '''),
            {'plan_code': plan_code}
        )

        # 여행계획 변경 이력 삭제
        session.execute(
            text('''
                DELETE FROM travel_plan_history
                WHERE plan_code = :plan_code
            '''),
            {'plan_code': plan_code}
        )

        # 여행계획 삭제
        result = session.execute(
            text('''
                DELETE FROM travel_plans
                WHERE plan_code = :plan_code
                AND user_code = :user_code
            '''),
            {
                'plan_code': plan_code,
                'user_code': user_code
            }
        )

        if result.rowcount != 1:
            session.rollback()

            return {
                'success': False,
                'message': '여행계획을 삭제할 수 없습니다.'
            }

        session.commit()

    except Exception as e:
        session.rollback()

        print('여행계획 삭제 오류:', e)

        return {
            'success': False,
            'message': '여행계획 삭제에 실패했습니다.'
        }

    return {
        'success': True,
        'message': '여행계획이 삭제되었습니다.'
    }

# 북마크 처리
@router.get("/mypage/bookmarks")
def mypage_bookmarks(
    request: Request,
    query: str = '',
    bookmark_type: str = '',
    sort: str = 'title',
    page: int = 1,
    session: Session = Depends(get_session)
):
    # 로그인한 회원의 고유번호
    user_code = request.session.get('user_code')

    if user_code is None:
        return RedirectResponse(
            url='/error/login-required',
            status_code=303
        )

    # 검색어 앞뒤 공백 제거
    query = query.strip()

    # 허용된 북마크 유형 검사
    if bookmark_type not in ('', 'place', 'free', 'review', 'plan'):
        bookmark_type = ''

    # 허용된 정렬 방식 검사
    if sort not in ('title', 'newest', 'oldest'):
        sort = 'title'

    # 정렬 방식
    if sort == 'oldest':
        order_by = 'ASC'
    else:
        order_by = 'DESC'

    # 북마크 목록
    bookmarks = []

    # 여행지 북마크 조회
    if bookmark_type in ('', 'place'):

        sql = text(f'''
            SELECT
                tb.travel_bookmark_code AS bookmark_code,
                tp.place_code AS target_code,
                tp.place_title AS title,
                'place' AS bookmark_type

            FROM travel_bookmarks tb

            JOIN travel_places tp
            ON tb.place_code = tp.place_code

            WHERE tb.user_code = :user_code
            AND tp.place_private = 0
            AND tp.place_title LIKE :query

            ORDER BY tb.travel_bookmark_code {order_by}
        ''')

        travel_bookmarks = session.execute(
            sql,
            {
                'user_code': user_code,
                'query': '%' + query + '%'
            }
        ).mappings().all()

        for row in travel_bookmarks:
            bookmarks.append(row)

    # 게시글 북마크 조회
    if bookmark_type != 'place':

        if bookmark_type == 'free':
            board_type = 'FREE'
        elif bookmark_type == 'review':
            board_type = 'REVIEW'
        elif bookmark_type == 'plan':
            board_type = 'PLAN'
        else:
            board_type = ''

        sql = text(f'''
            SELECT
                bb.bookmark_code,
                bp.board_code AS target_code,
                bp.board_title AS title,
                bp.board_type AS bookmark_type

            FROM board_bookmarks bb

            JOIN board_posts bp
            ON bb.board_code = bp.board_code

            WHERE bb.user_code = :user_code
            AND bp.board_private = 0
            AND bp.board_title LIKE :query
            AND (:board_type = '' OR bp.board_type = :board_type)

            ORDER BY bb.bookmark_code {order_by}
        ''')

        board_bookmarks = session.execute(
            sql,
            {
                'user_code': user_code,
                'query': '%' + query + '%',
                'board_type': board_type
            }
        ).mappings().all()

        for row in board_bookmarks:
            bookmarks.append(row)

    # 제목순 정렬
    if sort == 'title':
        bookmarks.sort(key=lambda row: row['title'])

    # 페이지 설정
    if page < 1:
        page = 1

    page_size = 10

    total_count = len(bookmarks)

    total_page = (
        total_count + page_size - 1
    ) // page_size

    if total_page > 0:
        page = min(page, total_page)

    page_start = (page - 1) * page_size

    bookmarks = bookmarks[
        page_start:page_start + page_size
    ]

    return templates.TemplateResponse(
        request=request,
        name='pages/mypage/bookmarks.html',
        context={
            'bookmarks': bookmarks,
            'query': query,
            'bookmark_type': bookmark_type,
            'sort': sort,
            'page': page,
            'total_page': total_page,
            'total_count': total_count
        }
    )

# 내 북마크 해제
@router.post('/mypage/bookmarks/delete')
def mypage_bookmark_delete(
    request: Request,
    bookmark_code: int = Form(),
    bookmark_type: str = Form(),
    session: Session = Depends(get_session)
):
    # 로그인한 회원의 고유번호
    user_code = request.session.get('user_code')

    # 게시글 북마크 해제
    if bookmark_type in ('FREE', 'REVIEW', 'PLAN'):

        sql = text('''
            DELETE FROM board_bookmarks
            WHERE bookmark_code = :bookmark_code
            AND user_code = :user_code
        ''')

    else:
        return {
            'success': False,
            'message': '잘못된 북마크 유형입니다.'
        }

    try:
        result = session.execute(
            sql,
            {
                'bookmark_code': bookmark_code,
                'user_code': user_code
            }
        )

        # 삭제된 북마크 개수 확인
        count = result.rowcount

        if count != 1:
            session.rollback()

            return {
                'success': False,
                'message': '해제할 수 없는 북마크입니다.'
            }

        # DB 저장
        session.commit()

    except Exception as e:
        session.rollback()

        print('북마크 해제 오류:', e)

        return {
            'success': False,
            'message': '북마크 해제에 실패했습니다.'
        }

    return {
        'success': True,
        'message': '북마크가 해제되었습니다.'
    }

@router.get("/mypage/posts")
def mypage_posts(
    request: Request,
    keyword: str = '',
    board_type: str = '',
    visibility: str = '',
    sort: str = 'newest',
    page: int = 1,
    session: Session = Depends(get_session)
):
    user_code = request.session.get('user_code')
    if user_code is None:
        return RedirectResponse(
            url='/error/login-required',
            status_code=303
        )

    keyword = keyword.strip()

    if board_type not in ('', 'FREE', 'REVIEW', 'PLAN'):
        board_type = ''

    if visibility not in ('', '0', '1'):
        visibility = ''

    if sort not in ('newest', 'oldest', 'views'):
        sort = 'newest'

    page = max(page, 1)
    page_size = 10

    # 정렬 컬럼은 입력값을 직접 SQL에 넣지 않고 허용된 SQL만 선택함
    order_by = {
        'newest': 'board_created_at DESC, board_code DESC',
        'oldest': 'board_created_at ASC, board_code ASC',
        'views': 'board_view_count DESC, board_code DESC'
    }[sort]

    where_sql = '''
        FROM board_posts
        WHERE user_code = :user_code
        AND (:keyword = '' OR board_title LIKE :search_keyword)
        AND (:board_type = '' OR board_type = :board_type)
        AND (:visibility = '' OR board_private = :visibility)
    '''
    params = {
        'user_code': user_code,
        'keyword': keyword,
        'search_keyword': '%' + keyword + '%',
        'board_type': board_type,
        'visibility': visibility
    }

    result = session.execute(
        text('SELECT COUNT(*) AS total_count ' + where_sql),
        params
    ).mappings().fetchone()

    total_count = result['total_count']

    total_page = (total_count + page_size - 1) // page_size

    if total_page > 0:
        page = min(page, total_page)

    posts = session.execute(
        text('''
            SELECT board_code, board_title, board_type,
                   board_private, board_view_count, board_created_at
        ''' + where_sql + f'''
            ORDER BY {order_by}
            LIMIT :page_start, :page_size
        '''), {**params, 'page_start': (page - 1) * page_size, 'page_size': page_size}
    ).mappings().all()

    return templates.TemplateResponse(
        request=request,
        name='pages/mypage/posts.html',
        context={
            'posts': posts, 'keyword': keyword, 'board_type': board_type,
            'visibility': visibility, 'sort': sort, 'page': page,
            'total_page': total_page, 'total_count': total_count
        }
    )

@router.post('/mypage/posts/{board_code}/visibility')
def mypage_post_visibility(
    request: Request,
    board_code: int,
    session: Session = Depends(get_session)
):
    user_code = request.session.get('user_code')
    if user_code is None:
        return RedirectResponse(
            url='/error/login-required',
            status_code=303
        )

    # 본인 글만 공개 상태를 전환함.
    result = session.execute(text('''
        UPDATE board_posts
        SET board_private = CASE WHEN board_private = 0 THEN 1 ELSE 0 END
        WHERE board_code = :board_code AND user_code = :user_code
    '''), {'board_code': board_code, 'user_code': user_code})
    if result.rowcount:
        session.commit()
    else:
        session.rollback()
    return RedirectResponse(url='/mypage/posts', status_code=303)

@router.get("/mypage/comments")
def mypage_comments(
    request: Request,
    keyword: str = '',
    board_type: str = '',
    comment_type: str = '',
    sort: str = 'newest',
    page: int = 1,
    session: Session = Depends(get_session)
):
    # 로그인한 회원의 고유 번호
    user_code = request.session.get('user_code')

    if user_code is None:
        return RedirectResponse(
            url='/error/login-required',
            status_code=303
        )

    # 검색어 앞뒤 공백 제거
    keyword = keyword.strip()

    # 허용된 게시글 유형만 사용
    if board_type not in ('', 'FREE', 'REVIEW', 'PLAN'):
        board_type = ''

    # 허용된 유형만 사용
    if comment_type not in ('', 'comment', 'reply'):
        comment_type = ''

    # 허용된 정렬값만 사용
    if sort not in ('newest', 'oldest'):
        sort = 'newest'

    if page < 1:
        page = 1

    page_size = 10
    page_start = (page - 1) * page_size

    # 댓글과 답글 구분
    type_condition = {
        '': '',
        'comment': 'AND bc.board_parent_comment_code IS NULL',
        'reply': 'AND bc.board_parent_comment_code IS NOT NULL'
    }[comment_type]

    # 최신순 또는 오래된 순
    order_by = {
        'newest': 'DESC',
        'oldest': 'ASC'
    }[sort]

    # 공통 검색 조건
    where_sql = f'''
        FROM board_comments bc
        JOIN board_posts bp
        ON bc.board_code = bp.board_code
        WHERE bc.user_code = :user_code
        AND (
            :keyword = ''
            OR bc.board_comment_content LIKE :search_keyword
        )
        AND (:board_type = '' OR bp.board_type = :board_type)
        {type_condition}
    '''

    params = {
        'user_code': user_code,
        'keyword': keyword,
        'search_keyword': '%' + keyword + '%',
        'board_type': board_type
    }

    # 전체 댓글 수
    sql_count = text(
        'SELECT COUNT(*) AS total_count ' + where_sql
    )

    result = session.execute(
        sql_count,
        params
    ).mappings().fetchone()

    total_count = result['total_count']

    total_page = (
        total_count + page_size - 1
    ) // page_size

    # 페이지 범위 조정
    if total_page > 0:
        page = min(page, total_page)

    page_start = (page - 1) * page_size

    # 실제 댓글·답글 조회
    sql_comments = text(f'''
        SELECT
            bc.board_comment_code,
            bc.board_comment_content,
            bc.board_parent_comment_code,
            bc.board_code,
            bp.board_title,
            bp.board_type

        {where_sql}

        ORDER BY bc.board_comment_code {order_by}
        LIMIT :page_start, :page_size
    ''')

    comments = session.execute(
        sql_comments,
        {
            **params,
            'page_start': page_start,
            'page_size': page_size
        }
    ).mappings().all()

    return templates.TemplateResponse(
        request=request,
        name='pages/mypage/comments.html',
        context={
            'comments': comments,
            'keyword': keyword,
            'board_type': board_type,
            'comment_type': comment_type,
            'sort': sort,
            'page': page,
            'total_page': total_page
        }
    )

# 내 임시저장 글 조회
@router.get("/mypage/drafts")
def mypage_drafts(
    request: Request,
    keyword: str = '',
    board_type: str = '',
    draft_type: str = '',
    sort: str = 'newest',
    page: int = 1,
    session: Session = Depends(get_session)
):
    # 로그인한 회원의 고유번호
    user_code = request.session.get('user_code')

    if user_code is None:
        return RedirectResponse(
            url='/error/login-required',
            status_code=303
        )

    # 검색어 앞뒤 공백 제거
    keyword = keyword.strip()

    # 허용된 게시판 유형 검사
    if board_type not in ('', 'FREE', 'REVIEW', 'PLAN'):
        board_type = ''

    # 허용된 초안 유형 검사
    if draft_type not in ('', 'NEW', 'EDIT'):
        draft_type = ''

    # 정렬 방식
    if sort == 'oldest':
        order_by = 'ASC'
    else:
        sort = 'newest'
        order_by = 'DESC'

    # 페이지 설정
    if page < 1:
        page = 1

    page_size = 10

    # 공통 검색 조건
    where_sql = '''
        FROM board_drafts
        WHERE user_code = :user_code
        AND (:keyword = '' OR board_draft_title LIKE :search_keyword)
        AND (:board_type = '' OR board_type = :board_type)
        AND (:draft_type = '' OR board_draft_status = :draft_type)
    '''

    params = {
        'user_code': user_code,
        'keyword': keyword,
        'search_keyword': '%' + keyword + '%',
        'board_type': board_type,
        'draft_type': draft_type
    }

    # 전체 임시저장 글 개수 조회
    result = session.execute(
        text('SELECT COUNT(*) AS total_count ' + where_sql),
        params
    ).mappings().fetchone()

    total_count = result['total_count']

    # 전체 페이지 수 계산
    total_page = (
        total_count + page_size - 1
    ) // page_size

    if total_page > 0:
        page = min(page, total_page)

    # 페이지네이션 매개변수 추가
    params['page_start'] = (page - 1) * page_size
    params['page_size'] = page_size

    # 임시저장 글 목록 조회
    sql = text(f'''
        SELECT
            board_draft_code,
            board_draft_title,
            board_draft_private,
            board_draft_created_at,
            board_type,
            board_draft_status,
            board_code

        {where_sql}

        ORDER BY
            board_draft_created_at {order_by},
            board_draft_code {order_by}

        LIMIT :page_start, :page_size
    ''')

    drafts = session.execute(
        sql,
        params
    ).mappings().all()

    return templates.TemplateResponse(
        request=request,
        name='pages/mypage/drafts.html',
        context={
            'drafts': drafts,
            'keyword': keyword,
            'board_type': board_type,
            'draft_type': draft_type,
            'sort': sort,
            'page': page,
            'total_page': total_page,
            'total_count': total_count
        }
    )

# 내 임시저장 글 삭제
@router.post('/mypage/drafts/delete')
def mypage_draft_delete(
    request: Request,
    board_draft_code: int = Form(),
    session: Session = Depends(get_session)
):
    # 로그인한 회원의 고유번호
    user_code = request.session.get('user_code')

    try:
        # 본인의 임시저장 글 삭제
        sql = text('''
            DELETE FROM board_drafts
            WHERE board_draft_code = :board_draft_code
            AND user_code = :user_code
        ''')

        result = session.execute(
            sql,
            {
                'board_draft_code': board_draft_code,
                'user_code': user_code
            }
        )

        # 삭제된 초안 개수 확인
        count = result.rowcount

        if count != 1:
            session.rollback()

            return {
                'success': False,
                'message': '삭제할 수 없는 임시저장 글입니다.'
            }

        # DB 저장
        session.commit()

    except Exception as e:
        session.rollback()

        print('임시저장 글 삭제 오류:', e)

        return {
            'success': False,
            'message': '임시저장 글 삭제에 실패했습니다.'
        }

    return {
        'success': True,
        'message': '임시저장 글이 삭제되었습니다.'
    }

# 추천/변경 이력
@router.get("/mypage/history")
def mypage_history(
    request: Request,
    query: str = '',
    sort: str = 'newest',
    plan_code: int = 0,
    history_version: int = 0,
    session: Session = Depends(get_session)
):
    user_code = request.session.get('user_code')

    if user_code is None:
        return RedirectResponse(
            url='/error/login-required',
            status_code=303
        )

    query = query.strip()

    if sort == 'oldest':
        order_by = 'tp.plan_created_at ASC, tp.plan_code ASC'

    else:
        sort = 'newest'
        order_by = 'tp.plan_created_at DESC, tp.plan_code DESC'

    sql = text(f'''
        SELECT
            tp.plan_code,
            tp.plan_title,
            tp.plan_created_at,
            tp.plan_is_modified

        FROM travel_plans tp

        WHERE tp.user_code = :user_code
        AND tp.plan_title LIKE :query

        ORDER BY {order_by}
    ''')

    plans = session.execute(
        sql,
        {
            'user_code': user_code,
            'query': '%' + query + '%'
        }
    ).mappings().all()

    # 여기에 선택한 여행계획 조회
    selected_plan = None
    histories = []
    selected_history = None

    if plan_code != 0:
        sql = text(
            '''
                SELECT
                    tp.plan_code,
                    tp.plan_title,
                    tp.plan_created_at,
                    tp.plan_is_modified
                FROM travel_plans tp
                WHERE tp.user_code = :user_code
                AND tp.plan_code = :plan_code
            '''
        )

        selected_plan = session.execute(
            sql,
            {
                'user_code': user_code,
                'plan_code': plan_code
            }
        ).mappings().first()

    # 선택한 여행계획의 변경 이력 조회
    if selected_plan is not None:
        sql = text (
            '''
                SELECT
                    plan_history_code,
                    plan_code,
                    user_code,
                    history_version,
                    history_before,
                    history_after,
                    history_type,
                    history_created_at
            FROM travel_plan_history
            WHERE user_code = :user_code
            AND plan_code = :plan_code
            ORDER BY history_version ASC
            '''
        )

        histories = session.execute(
            sql,
            {
                'user_code': user_code,
                'plan_code': plan_code
            }
        ).mappings().all()

    # 선택한 버전 조회
    if history_version == 0 and histories:
        history_version = histories[0]['history_version']
    for history in histories:
        if history['history_version'] == history_version:
            selected_history = history
            break

    before_data = {}
    after_data = {}

    if selected_history is not None:
        if selected_history['history_before']:
            before_data = json.loads(
                selected_history['history_before']
            )

        if selected_history['history_after']:
            after_data = json.loads(
                selected_history['history_after']
            )

    return templates.TemplateResponse(
        request=request,
        name="pages/mypage/history.html",
        context={
            'query': query,
            'sort': sort,
            'plans': plans,
            'selected_plan': selected_plan,
            'histories': histories,
            'history_version': history_version,
            'selected_history': selected_history,
            'before_data': before_data,
            'after_data': after_data
        }
    )

# 문의
@router.get("/mypage/tickets")
def mypage_tickets(
    request: Request,
    query: str = '',
    answer_status: str = '',
    sort: str = 'newest',
    session: Session = Depends(get_session)
):
    # 로그인한 회원의 고유번호
    user_code = request.session.get('user_code')

    # 검색어 앞뒤 공백 제거
    query = query.strip()

    # 문의 상태 구분
    if answer_status == 'pending':
        support_status = 'PENDING'
    elif answer_status == 'answered':
        support_status = 'ANSWERED'
    else:
        support_status = ''

    # 정렬 방식
    if sort == 'oldest':
        support_sort = 'ASC'
    else:
        support_sort = 'DESC'

    # 내 문의 조회
    sql = text(f'''
        SELECT
            support_code,
            support_title,
            support_created_at,
            support_status
        FROM support_tickets
        WHERE user_code = :user_code
        AND support_title LIKE :query
        AND (
            :support_status = ''
            OR support_status = :support_status
        )
        ORDER BY support_created_at {support_sort}
    ''')

    tickets = session.execute(
        sql,
        {
            'user_code': user_code,
            'query': '%' + query + '%',
            'support_status': support_status
        }
    ).mappings().all()

    return templates.TemplateResponse(
        request=request,
        name='pages/mypage/tickets.html',
        context={
            'tickets': tickets,
            'query': query,
            'answer_status': answer_status,
            'sort': sort
        }
    )

@router.get("/mypage/tickets/detail")
@router.get("/mypage/tickets/answered")
def mypage_ticket_detail(
    request: Request,
    support_code: int,
    session: Session = Depends(get_session)
):
    user_code = request.session.get('user_code')

    # 내 문의 상세 조회
    sql = text('''
        SELECT *
        FROM support_tickets
        WHERE support_code = :support_code
        AND user_code = :user_code
    ''')

    ticket = session.execute(
        sql,
        {
            'support_code': support_code,
            'user_code': user_code
        }
    ).mappings().first()

    # 문의가 존재하지 않는 경우
    if ticket is None:
        return RedirectResponse(
            url='/mypage/tickets',
            status_code=303
        )

    # 답변 상태에 따른 화면 구분
    if ticket['support_status'] == 'ANSWERED':
        page_name = 'pages/mypage/ticket_answered.html'
    else:
        page_name = 'pages/mypage/ticket_detail.html'

    # 닉네임 색상 구성
    nickname = request.session.get('user_nickname', '')
    colors = request.session.get('user_nickname_color', [])

    nickname_result = []

    for i in range(len(nickname)):
        color = ''

        if len(colors) == 1:
            color = colors[0]

        elif i < len(colors):
            color = colors[i]

        nickname_result.append({
            'character': nickname[i],
            'color': color
        })

    return templates.TemplateResponse(
        request=request,
        name=page_name,
        context={
            'ticket': ticket,
            'nickname_result': nickname_result
        }
    )

# 내 문의 수정
@router.post('/mypage/tickets/edit')
def mypage_ticket_edit(
    request: Request,
    support_code: int = Form(),
    support_content: str = Form(),
    session: Session = Depends(get_session)
):
    # 로그인한 회원의 고유번호
    user_code = request.session.get('user_code')

    # 문의 내용 앞뒤 공백 제거
    support_content = support_content.strip()

    # 문의 내용 공백 검사
    if not support_content:
        return {
            'success': False,
            'message': '문의 내용을 입력해주세요.'
        }

    try:
        # 내 문의 수정
        sql = text('''
            UPDATE support_tickets
            SET support_content = :support_content
            WHERE support_code = :support_code
            AND user_code = :user_code
            AND support_status = 'PENDING'
        ''')

        result = session.execute(
            sql,
            {
                'support_content': support_content,
                'support_code': support_code,
                'user_code': user_code
            }
        )

        # 수정된 문의 수 확인
        count = result.rowcount

        if count != 1:
            session.rollback()

            return {
                'success': False,
                'message': '수정할 수 없는 문의입니다.'
            }

        # DB 저장
        session.commit()

    except Exception as e:
        session.rollback()

        print('문의 수정 오류:', e)

        return {
            'success': False,
            'message': '문의 수정에 실패했습니다.'
        }

    return {
        'success': True,
        'message': '문의가 수정되었습니다.'
    }

# 내 문의 삭제
@router.post('/mypage/tickets/delete')
def mypage_ticket_delete(
    request: Request,
    support_code: int = Form(),
    session: Session = Depends(get_session)
):
    # 로그인한 회원의 고유번호
    user_code = request.session.get('user_code')

    try:
        # 내 문의 삭제
        sql = text('''
            DELETE FROM support_tickets
            WHERE support_code = :support_code
            AND user_code = :user_code
        ''')

        result = session.execute(
            sql,
            {
                'support_code': support_code,
                'user_code': user_code
            }
        )

        # 삭제된 문의 수 확인
        count = result.rowcount

        if count != 1:
            session.rollback()

            return {
                'success': False,
                'message': '삭제할 수 없는 문의입니다.'
            }

        # DB 저장
        session.commit()

    except Exception as e:
        session.rollback()

        print('문의 삭제 오류:', e)

        return {
            'success': False,
            'message': '문의 삭제에 실패했습니다.'
        }

    return {
        'success': True,
        'message': '문의가 삭제되었습니다.',
        'redirect': '/mypage/tickets'
    }










# 안 쓰는 것

# @router.get("/mypage/contact")
# def mypage_contact(request: Request):
#     return templates.TemplateResponse(request=request, name="pages/mypage/contact.html")

# @router.get("/mypage/plans/jeju")
# def mypage_plan_jeju(request: Request):
#     return templates.TemplateResponse(request=request, name="pages/mypage/plan_jeju.html")

# @router.get("/mypage/plans/seoul")
# def mypage_plan_seoul(request: Request):
#     return templates.TemplateResponse(request=request, name="pages/mypage/plan_seoul.html")
