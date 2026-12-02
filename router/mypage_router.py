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

    return templates.TemplateResponse(
        request=request,
        name='pages/mypage/profile.html',
        context={'recent_posts': recent_posts}
    )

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
    
    user_code = request.session.get('user_code')

    sql = text('''
        SELECT
            user_id,
            user_nickname,
            user_email,
            user_phone
        FROM users
        WHERE user_code = :user_code
    ''')

    user = session.execute(
        sql,
        {'user_code': user_code}
    ).mappings().first()

    if user is None:
        return RedirectResponse(
            url='/error/login-required',
            status_code=303
        )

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
            user_email = :user_email,
            user_phone = :user_phone
        WHERE user_code = :user_code
    ''')

    session.execute(
        sql,
        {
            'user_nickname': nickname,
            'user_email': profile_email,
            'user_phone': profile_phone,
            'user_code': user_code
        }
    )

    # 새 비밀번호가 입력된 경우에만 변경
    if profile_password:
        hashed = crypt(profile_password)

        sql_pw = text('''
            UPDATE users
            SET user_pw = :user_pw
            WHERE user_code = :user_code
        ''')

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
    request.session['user_email'] = profile_email
    request.session['user_phone'] = profile_phone

    # 회원정보 수정 완료
    return {
        'success': True,
        'message': '회원정보가 수정되었습니다.',
        'redirect': '/mypage'
    }
    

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

    total_count = session.execute(
        text('SELECT COUNT(*) ' + where_sql), params
    ).scalar_one()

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
        comment_type = ''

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
        {type_condition}
    '''

    params = {
        'user_code': user_code,
        'keyword': keyword,
        'search_keyword': '%' + keyword + '%'
    }

    # 전체 댓글 수
    sql_count = text(
        'SELECT COUNT(*) ' + where_sql
    )

    total_count = session.execute(
        sql_count,
        params
    ).scalar_one()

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
            'comment_type': comment_type,
            'sort': sort,
            'page': page,
            'total_page': total_page
        }
    )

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
