"""관리자 화면 반환, 회원·게시판·문의·FAQ·여행지 관리 및 Elasticsearch 동기화."""
from pathlib import Path
from fastapi import APIRouter, Request, Depends, Form, UploadFile, File, HTTPException
from fastapi.templating import Jinja2Templates

from config import DATABASE_URL, ELASTIC_ENDPOINT, OPENAI_API_KEY, ES_INDEX
from sqlalchemy import text
from sqlmodel import create_engine, Session

from datetime import date, datetime
from dateutil.relativedelta import relativedelta

from sqlalchemy.exc import SQLAlchemyError

import shutil
import uuid

from openai import OpenAI, OpenAIError

from elasticsearch import Elasticsearch, ApiError, TransportError

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

engine = create_engine(DATABASE_URL, echo=True)
es = Elasticsearch(ELASTIC_ENDPOINT)

def get_session():
    with Session(engine) as session :
        yield session

@router.get("/admin")
def admin_dashboard_index(
    request: Request, 
    session: Session = Depends(get_session),
    ticketsPage: int = 1,
    postsPage: int = 1,
    reportsPage: int = 1):

    try :
        # 1. 전체 회원 수 조회
        sql_users_cnt = text('''
            select count(*) as usersCnt
            from users
        ''')
        users_cnt = session.execute(sql_users_cnt).mappings().fetchone()

        # 2. 최근 1개월 조회 기준 설정
        today = date.today()
        oneMonth = today - relativedelta(months=1) 

	    # 3. 전체 게시글 수 조회
        sql_posts_all = text('''
            select count(*) as postsAllCnt
            from board_posts
        ''')
        posts_all_cnt = session.execute(sql_posts_all).mappings().fetchone()

        # 4. 최근 게시글 조회 및 페이징
        sql_posts_cnt = text('''
            select count(*) as postsCnt
            from board_posts as bp
            where board_created_at >= :oneMonth
        ''')

        posts_cnt = session.execute(sql_posts_cnt,{
            'oneMonth': oneMonth
        }).mappings().fetchone()

        posts_page_count = posts_cnt['postsCnt']
        posts_total_page = int(posts_page_count / 5)

        if posts_page_count % 5 != 0:
            posts_total_page += 1

        # 전체 페이지 수가 0이라면 postsPage를 1로 설정
        if posts_total_page == 0 :
            postsPage = 1

        # 현재 페이지가 1보다 작다면 1로 설정
        elif postsPage < 1 :
            postsPage = 1

        # 현재 페이지가 전체 페이지 수를 초과한다면
        # 마지막 페이지 번호로 변경
        elif postsPage > posts_total_page :
            postsPage = posts_total_page

        # posts_page_view 계산
        posts_page_view = (postsPage * 5) - 5

        sql_posts = text('''
            select 
                bp.board_code,
                bp.board_title,
                bp.board_type,
                u.user_nickname,
                bp.board_created_at 
            from board_posts as bp
            join users as u 
            on (u.user_code = bp.user_code)
            where bp.board_created_at >= :oneMonth
            order by bp.board_created_at desc, bp.board_code desc
            limit :posts_page_view, 5
        ''')
        posts = session.execute(sql_posts, {
            'oneMonth': oneMonth,
            'posts_page_view' : posts_page_view
        }).mappings().fetchall()

        # 5. 전체 여행지 수 조회
        sql_places_cnt = text('''
            select count(*) as placesCnt
            from travel_places
        ''')
        places_cnt = session.execute(sql_places_cnt).mappings().fetchone()

        # 6. 문의 처리 대기 조회 및 페이징
        sql_tickets_pending_cnt = text('''
            select count(*) as pendingCnt
            from support_tickets
            where support_status = "PENDING"
        ''')
        tickets_cnt = session.execute(sql_tickets_pending_cnt).mappings().fetchone()

        tickets_page_count = tickets_cnt['pendingCnt']
        tickets_total_page = int(tickets_page_count / 5)

        if tickets_page_count % 5 != 0:
            tickets_total_page += 1

        # 전체 페이지 수가 0인 경우 처리
        if tickets_total_page == 0 :
            ticketsPage = 1

        # 현재 페이지가 1보다 작은 경우 처리
        elif ticketsPage < 1 :
            ticketsPage = 1

        # 현재 페이지가 전체 페이지 수를 초과하는 경우 처리
        elif ticketsPage > tickets_total_page :
            ticketsPage = tickets_total_page

        # tickets_page_view 계산
        tickets_page_view = (ticketsPage * 5) - 5

        sql_tickets_pending = text('''
            select 
                support_code,
                support_title
            from support_tickets
            where support_status = "PENDING"
            order by support_created_at desc, support_code desc
            limit :tickets_page_view, 5
        ''')
        tickets_pending = session.execute(sql_tickets_pending, {
            'tickets_page_view' : tickets_page_view
        }).mappings().fetchall()

        # 7. 최근 신고 접수 내역 조회 및 페이징
        sql_reports_cnt = text('''
            select count(*) as reportsCnt
            from board_reports
            where board_report_created_at >= :oneMonth
        ''')
        reports_cnt = session.execute(sql_reports_cnt, {
            'oneMonth' : oneMonth
        }).mappings().fetchone()

        reports_page_count = reports_cnt['reportsCnt']
        reports_total_page = int(reports_page_count / 5)

        if reports_page_count % 5 != 0:
            reports_total_page += 1

        # 전체 페이지 수가 0인 경우 처리
        if reports_total_page == 0 :
            reportsPage = 1

        # 현재 페이지가 1보다 작은 경우 처리
        elif reportsPage < 1 :
            reportsPage = 1

        # 현재 페이지가 전체 페이지 수를 초과하는 경우 처리
        elif reportsPage > reports_total_page :
            reportsPage = reports_total_page

        # reports_page_view 계산
        reports_page_view = (reportsPage * 5) - 5

        sql_reports = text('''
            select 
                br.report_code,
                bp.board_title,
                br.report_reason,
                br.board_report_created_at,
                br.board_report_status
            from board_reports as br
            join board_posts as bp
            on (br.board_code = bp.board_code)
            where br.board_report_created_at >= :oneMonth
            order by br.board_report_created_at desc, br.report_code desc
            limit :reports_page_view, 5
        ''')
        reports = session.execute(sql_reports,{
            'reports_page_view' : reports_page_view,
            'oneMonth' : oneMonth
        }).mappings().fetchall()
    except SQLAlchemyError as e :
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='관리자 대시보드 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    return templates.TemplateResponse(request, "pages/admin/dashboard/index.html",{
        'usersCnt' : users_cnt['usersCnt'],
        'placesCnt' : places_cnt['placesCnt'],
        'pendingCnt' : tickets_cnt['pendingCnt'],
        'ticketsPending' : tickets_pending,
        'tickets_total_page': tickets_total_page,
        'ticketsPage': ticketsPage,
        'posts_total_page': posts_total_page,
        'postsPage': postsPage,
        'posts' : posts,
        'reports_total_page': reports_total_page,
        'reportsPage': reportsPage,
        'reports' : reports,
        'posts_all_cnt' : posts_all_cnt
    })

@router.get("/admin/support")
def admin_support_list(
    request: Request,
    session: Session = Depends(get_session),
    ticketsPage: int = 1):

    query = request.query_params.get('query', '').strip()
    status = request.query_params.get('status', '전체')
    sort = request.query_params.get('sort', '최신순')

    # 1. 허용할 상태 목록 선언
    # statusTypes : 전체, 답변 대기, 답변 완료
    statusTypes = ['전체', '답변 대기', '답변 완료']

    # 2. 허용할 정렬 목록 선언
    # sortTypes : 최신순, 오래된 순
    sortTypes = ['최신순', '오래된 순']

    # 3. status가 statusTypes에 포함되지 않는 경우
        # status를 '전체'로 변경
    if status not in statusTypes :
        status = '전체'

    # 4. sort가 sortTypes에 포함되지 않는 경우
        # sort를 '최신순'으로 변경
    if sort not in sortTypes :
        sort = '최신순'

    if status == '답변 대기' :
        support_status = 'PENDING'
    elif status == '답변 완료' :
        support_status = 'ANSWERED'
    else :
        support_status = 'ALL'

    if sort == '오래된 순':
        support_sort = 'asc'
    else:
        support_sort = 'desc'

    # 1. try문 선언
    try :

        # 기존 전체 데이터 개수 조회
        sql_tickets_pending_cnt = text('''
            select count(*) as pendingCnt
            from support_tickets as st
            join users as u
            on st.user_code = u.user_code
            where (st.support_title like :query or st.support_content like :query)
            and (:support_status = 'ALL' or st.support_status = :support_status)
        ''')

        tickets_cnt = session.execute(sql_tickets_pending_cnt, {
            'query' : f'%{query}%',
            'support_status' : support_status
        }).mappings().fetchone()

        # 기존 전체 페이지 수 계산
        tickets_page_count = tickets_cnt['pendingCnt']
        tickets_total_page = int(tickets_page_count / 5)

        if tickets_page_count % 5 != 0:
            tickets_total_page += 1

        # 기존 페이지 범위 및 offset 검증
        # 1. tickets_total_page가 0인 경우
            # tickets_total_page를 1로 변경
        if tickets_total_page == 0 :
            tickets_total_page = 1
    
        # 2. ticketsPage가 1보다 작은 경우
            # ticketsPage를 1로 변경
        if ticketsPage < 1 :
            ticketsPage = 1

        # 3. ticketsPage가 tickets_total_page보다 큰 경우
            # ticketsPage를 tickets_total_page로 변경
        if ticketsPage > tickets_total_page :
            ticketsPage = tickets_total_page

        # 4. 최종 검증된 페이지를 기준으로 offset 계산
        tickets_page_view = (ticketsPage * 5) - 5

        # 기존 고객 문의 목록 조회
        sql_tickets = text(f'''
            select 
                st.support_code,
                st.support_title,
                st.support_created_at,
                st.support_status,
                u.user_nickname 
            from support_tickets as st
            join users as u
            on st.user_code = u.user_code
            where (st.support_title like :query or st.support_content like :query)
            and (:support_status = 'ALL' or st.support_status = :support_status)
            order by st.support_created_at {support_sort}, st.support_code {support_sort}
            limit :tickets_page_view, 5
        ''')

        tickets = session.execute(sql_tickets, {
            'tickets_page_view' : tickets_page_view,
            'query' : f'%{query}%',
            'support_status' : support_status
        }).mappings().fetchall()
        
    # 2. except SQLAlchemyError as e 활용
    except SQLAlchemyError as e:
        # 3. 기존 프로젝트 형식에 맞춰 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 4. HTTPException 반환
        raise HTTPException(
            status_code=503,
            detail='고객 문의 목록 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    # 5. 기존 TemplateResponse 유지
    return templates.TemplateResponse(request, "pages/admin/support/list.html", {
        'tickets' : tickets,
        'tickets_total_page': tickets_total_page,
        'ticketsPage': ticketsPage,
        'query' : query,
        'status' : status,
        'sort' : sort
    })

@router.get("/admin/support/detail")
def admin_support_detail(
    request: Request,
    support_code: int,
    session: Session = Depends(get_session)):

    # 기존 support_code 유효성 검증 유지
    # 1. support_code가 1보다 작은 경우
    if support_code < 1 :
        # 2. raise HTTPException 활용
        # status_code : 400
        # detail : 유효하지 않은 문의번호입니다.
        raise HTTPException(
            status_code=400,
            detail='유효하지 않은 문의번호입니다.'
        )

    # 1. try문 선언
    try :

        # 2. 기존 sql_support_detail 선언
        sql_support_detail = text('''
            select 
                st.support_code,
                st.support_title,
                st.support_status,
                st.support_created_at,
                st.support_content,
                st.support_answer,
                st.support_answered_at,
                u.user_nickname 
            from support_tickets as st
            join users as u
            on st.user_code = u.user_code
            where support_code = :support_code
        ''')

        # 3. 기존 support_detail 조회
        support_detail = session.execute(sql_support_detail, {
            'support_code' : support_code
        }).mappings().fetchone()

        # 4. 기존 None 검증 및 HTTP 404 처리
        if support_detail is None :
            # 2. raise HTTPException 활용
            raise HTTPException(
                status_code=404,
                detail='해당 문의 내역이 존재하지 않습니다.'
            )

    # 5. except SQLAlchemyError as e 활용
    except SQLAlchemyError as e:
        # 6. 기존 프로젝트 형식에 맞춰 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 7. raise HTTPException 활용
        raise HTTPException(
            status_code=503,
            detail='고객 문의 상세 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    # 8. 기존 TemplateResponse 유지
    return templates.TemplateResponse(request, "pages/admin/support/detail.html", {
        'support_detail' : support_detail
    })

@router.post("/admin/support/answered")
async def admin_support_answered(
    request: Request,
    session: Session = Depends(get_session)):

    # 1. try문을 활용하여 JSON 요청 데이터 수신
    try:
        data = await request.json()
    except ValueError :
    # 2. except ValueError 활용
        # 3. 실패 응답 반환
        # result : fail
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    # 1. isinstance()를 활용하여 data가 dict 타입인지 검증
    if not isinstance(data, dict) :
        # 2. dict 타입이 아닌 경우 실패 응답 반환
        # result : fail
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    answer = data.get('answer')
    supportCode = data.get('supportCode')

    # 1. answer가 str 타입인지 검증
    if not isinstance(answer, str) :
        # 아닌 경우 fail 반환
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 답변 내용입니다.'
        }

    # 2. answer 앞뒤 공백 제거
    answer = answer.strip()

    # 3. answer가 빈 문자열인지 검증
        # 빈 문자열인 경우 fail 반환
    if answer == '' :
        return {
            'result' : 'fail',
            'msg' : '답변 내용을 입력해주세요.'
        }

    # 1. try문 선언
    try :
        # 2. 기존 answer.encode('utf-8') 길이 검증 유지
        if len(answer.encode('utf-8')) > 65535 :
            return {
                'result' : 'fail',
                'msg' : '답변 내용이 너무 깁니다.'
            }

    # 3. except UnicodeEncodeError 활용
    except UnicodeEncodeError :
        # 4. 실패 응답 반환
        # result : fail
        # msg : 유효하지 않은 답변 내용입니다.
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 답변 내용입니다.'
        }

    # 1. supportCode가 str 타입인지 검증
    # 2. isascii(), isdigit() 활용
    if not isinstance(supportCode, str) or not supportCode.isascii() or not supportCode.isdigit() :
        return {
            'result' : 'fail',
            'msg' : '유효한 문의 코드가 아닙니다.'
        }

    # 3. try문을 활용하여 int 타입으로 변환
    # except ValueError 처리
    try:
        supportCode = int(supportCode)
    except ValueError :
        return {
            'result' : 'fail',
            'msg' : '유효한 문의 코드가 아닙니다.'
        }
    
    # 4. supportCode가 1보다 작은지 검증
    if supportCode < 1 :
        return {
            'result' : 'fail',
            'msg' : '유효한 문의 코드가 아닙니다.'
        }

    # 1. request.session.get()을 활용하여 user_code 가져오기
    # 변수명 : admin_code
    admin_code = request.session.get('user_code')

    # 2. admin_code가 정수 타입이고 1 이상인지 검증
    if type(admin_code) != int or admin_code < 1 :
        # 유효하지 않은 경우 HTTPException
        # status_code : 403
        # detail : 유효하지 않은 관리자 정보입니다.
        raise HTTPException(
            status_code=403,
            detail='유효하지 않은 관리자 정보입니다.'
        )

    # E. 문의 존재 여부 검증
    # 1. try문 선언
    try :
        # 2. support_tickets 조회 SQL 선언
        # where support_code = :supportCode
        # for update
        sql_support = text('''
            select support_status
            from support_tickets
            where support_code = :support_code
            for update
        ''')

        # 3. session.execute()를 활용하여 조회
        # mappings().fetchone()
        support = session.execute(sql_support,{
            'support_code' : supportCode
        }).mappings().fetchone()

        # 4. 조회 결과가 None인 경우
            # session.rollback()
            # result : fail
            # msg : 해당 문의 내역이 존재하지 않습니다.
        if support is None :
            session.rollback()
            return {
                'result' : 'fail',
                'msg' : '해당 문의 내역이 존재하지 않습니다.'
            }

        # F. 기존 답변 및 상태 검증
        # 5. support_status가 ANSWERED인 경우
            # session.rollback()
            # result : fail
            # msg : 이미 답변이 완료된 문의입니다.
        if support['support_status'] == 'ANSWERED' :
            session.rollback()
            return {
                'result' : 'fail',
                'msg' : '이미 답변이 완료된 문의입니다.'
            }

        # 6. support_status가 PENDING이 아닌 경우
            # session.rollback()
            # result : fail
            # msg : 답변을 등록할 수 없는 문의 상태입니다.
        if support['support_status'] != 'PENDING' :
            session.rollback()
            return {
                'result' : 'fail',
                'msg' : '답변을 등록할 수 없는 문의 상태입니다.'
            }

        # G. 기존 UPDATE 및 트랜잭션 처리

        # 7. 기존 sql_answer 선언
        today = datetime.now()

        sql_answer = text('''
            update support_tickets
            set 
                answer_admin_code = :admin_code,
                support_answered_at = :today, 
                support_answer = :answer,
                support_status = 'ANSWERED'
            where support_code = :supportCode
        ''')

        # 8. 기존 session.execute() 실행
        session.execute(sql_answer, {
            'admin_code' : admin_code,
            'today' : today,
            'answer' : answer,
            'supportCode' : supportCode
        })

        # 9. session.commit()
        session.commit()

    # H. SQLAlchemyError 예외 처리
    # 10. except SQLAlchemyError as e 활용
    except SQLAlchemyError as e:
        # 11. session.rollback()
        session.rollback()
        # 12. 기존 프로젝트 형식에 맞춰 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 13. raise HTTPException 활용
        # status_code : 503
        # detail : 고객 문의 답변 등록 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.
        raise HTTPException(
            status_code=503,
            detail='고객 문의 답변 등록 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    # 14. 성공 응답 반환
    # result : success
    # msg : 답변 등록이 정상적으로 완료되었습니다.
    return {
        'result' : 'success',
        'msg' : '답변 등록이 정상적으로 완료되었습니다.'
    }

@router.get("/admin/members")
def admin_members_list(
    request: Request,
    session: Session = Depends(get_session),
    membersPage: int = 1):

    query = request.query_params.get('query', '')
    status = request.query_params.get('status', '전체')
    sort = request.query_params.get('sort', '오름차순')

    # 기존 검색어 및 필터 유효성 검증
    # 1. 검색어 앞뒤 공백 제거
    query = query.strip()

    # 2. 허용되는 회원 상태 목록 선언
    # 전체, 정상, 이용 제한
    statusTypes = ['전체', '정상', '이용 제한']

    # 3. 허용되지 않는 status라면 '전체'로 변경
    if status not in statusTypes :
        status = '전체'

    # 4. 허용되는 정렬 조건 목록 선언
    # 오름차순, 내림차순
    sortTypes = ['오름차순', '내림차순']

    # 기존 회원 상태 및 정렬 조건 변환
    # 5. 허용되지 않는 sort라면 '오름차순'으로 변경
    if sort not in sortTypes :
        sort = '오름차순'

    if status == '정상':
        member_status = 'ACTIVE'
    elif status == '이용 제한':
        member_status = 'SUSPENDED'
    else:
        member_status = 'ALL'

    if sort == '오름차순':
        member_sort = 'asc'
    else:
        member_sort = 'desc'

    try:
        # 1. 기존 sql_users_cnt 및 COUNT 실행
        sql_users_cnt = text('''
            select count(*) as usersCnt
            from users
            where (user_nickname like :query or user_id like :query)
            and (:member_status = 'ALL' or user_status = :member_status)
        ''')

        users_cnt = session.execute(sql_users_cnt, {
            'query' : f'%{query}%',
            'member_status' : member_status
        }).mappings().fetchone()

        # 2. 전체 페이지 수 계산
        member_page_count = users_cnt['usersCnt']
        members_total_page = int(member_page_count / 5)

        if member_page_count % 5 != 0:
            members_total_page += 1

        # 3. 요청 페이지 범위 보정
        if member_page_count == 0 :
            membersPage = 1
        elif membersPage < 1 :
            membersPage = 1
        elif membersPage > members_total_page :
            membersPage = members_total_page

        # 4. 조회 시작 위치 계산
        members_page_view = (membersPage * 5) - 5

        # 5. 기존 sql_users 및 회원 목록 조회 실행
        sql_users = text(f'''
            select 
                user_code,
                user_id,
                user_nickname,
                user_status
            from users
            where (user_nickname like :query or user_id like :query)
            and (:member_status = 'ALL' or user_status = :member_status)
            order by user_code {member_sort}
            limit :members_page_view, 5
        ''')

        users = session.execute(sql_users, {
            'members_page_view' : members_page_view,
            'query' : f'%{query}%',
            'member_status' : member_status
        }).mappings().fetchall()

    except SQLAlchemyError as e:
        # 6. 기존 프로젝트 형식에 맞춰 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 7. HTTPException 503 반환을 위한 raise
        raise HTTPException(
            status_code=503,
            detail='회원 목록 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    # 8. 기존 TemplateResponse 반환
    return templates.TemplateResponse(request, "pages/admin/members/list.html", {
        'users' : users,
        'members_total_page' : members_total_page,
        'membersPage' : membersPage,
        'query' : query,
        'status' : status,
        'sort' : sort
    })

@router.get("/admin/members/detail")
def admin_members_detail(
    request: Request,
    user_code: int,
    session: Session = Depends(get_session)):

    try:
        # 1. 기존 sql_member_detail 및 회원 정보 조회
        sql_member_detail = text('''
            select 
                user_code,
                user_id,
                user_nickname,
                user_status,
                user_email,
                user_phone 
            from users
            where user_code = :user_code
        ''')

        member_detail = session.execute(sql_member_detail, {
            'user_code' : user_code
        }).mappings().fetchone()

        # 2. 존재하지 않는 회원 404 처리
        if member_detail is None :
            raise HTTPException(
                status_code=404,
                detail='존재하지 않는 회원입니다.'
            )
        
        # 3. 이메일 마스킹
        # 1. id_result 기본값을 '-'로 선언
        id_result = '-'

        # 2. member_detail에서 이메일 가져오기
        email = member_detail['user_email']

        # 3. 이메일이 None 또는 빈 문자열이 아닌지 검증
        if email is not None and email != '' :
            # 4. 이메일을 @ 기준으로 분리
            email_list = email.split('@')

            # 5. 분리된 결과가 정확히 2개인지 검증
            # 아이디와 도메인이 비어 있지 않은지도 검증
            if len(email_list) == 2 and email_list[0] != '' and email_list[1] != '':

                # 6. 이메일 아이디와 도메인 변수 선언
                email_id = email_list[0]
                email_domain = email_list[1]

                # 7. 이메일 아이디 길이가 3 이하라면 전체 마스킹
                if len(email_id) <= 3 :
                    email_id = '*' * len(email_id)
                    id_result = f'{email_id}@{email_domain}'
                # 8. 그 외에는 기존 앞 3자리 유지 및 나머지 마스킹
                else :
                    id_masking = '*' * len(email_id[3:])
                    id_result = f'{email_id[:3]}{id_masking}@{email_domain}'

        # 4. 전화번호 마스킹
        # 1. phone_result 기본값을 '-'로 선언
        phone_result = '-'

        # 2. member_detail에서 전화번호 가져오기
        phone = member_detail['user_phone']

        # 3. 전화번호가 None 또는 빈 문자열이 아닌지 검증
        if phone is not None and phone != '' :

            # 4. 전화번호를 '-' 기준으로 분리
            phone_list = phone.split('-')

            phone_flag = True
            # 5. 분리된 결과가 정확히 3개인지 검증
            # 각 항목이 비어 있지 않은지 검증
            # 각 항목이 숫자로 구성되어 있는지 검증 (isdigit)
            if len(phone_list) == 3 :
                for ph in phone_list :
                    if ph == '' or not ph.isdigit() :
                        phone_flag = False
                        break

                # 6. phone_1, phone_2, phone_3 변수 선언
                if phone_flag == True :
                    phone_1 = phone_list[0]
                    phone_2 = phone_list[1]
                    phone_3 = phone_list[2]

                    # 7. 가운데 전화번호 전체 마스킹
                    # 문자열 곱셈 활용
                    phone_2 = '*' * len(phone_2)

                    # 8. 최종 phone_result 생성
                    phone_result = f'{phone_1}-{phone_2}-{phone_3}'

        # 5. 기존 sql_report_history 및 상태 변경 이력 조회
        sql_report_history = text('''
            select 
                history_created_at,
                history_status_before,
                history_status_after,
                history_reason
            from user_status_history
            where user_code = :user_code
            order by history_created_at desc
        ''')

        report_history = session.execute(sql_report_history, {
            'user_code' : user_code
        }).mappings().fetchall()

    except SQLAlchemyError as e:
        # 6. 기존 MariaDB 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 7. HTTPException 503 처리
        raise HTTPException(
            status_code=503,
            detail='회원 상세 정보 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    # 8. 기존 TemplateResponse 반환
    return templates.TemplateResponse(request, "pages/admin/members/detail.html",{
        'member_detail' : member_detail,
        'id_result' : id_result,
        'phone_result' : phone_result,
        'report_history' : report_history
    })

@router.post('/admin/members/detail/status')
async def admin_members_detail_status(
    request: Request,
    session: Session = Depends(get_session)
):

    try:
        # 1. 기존 JSON 요청 데이터 수신
        data = await request.json()

    except ValueError:
        # 2. JSON 파싱 실패 시 실패 응답 반환
        # result : fail
        # msg : 잘못된 요청 데이터입니다.
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    # 3. data가 dict 타입인지 검증
    # isinstance() 활용
    if not isinstance(data, dict) :
        # 4. dict 타입이 아닌 경우 실패 응답 반환
        # result : fail
        # msg : 잘못된 요청 데이터입니다.
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    user_code = data.get('userCode')

    # 1. user_code가 문자열인지 검증
    # isinstance() 활용
    if not isinstance(user_code, str) :
        return {
            'result' : 'fail',
            'msg' : '잘못된 회원 코드입니다.'
        }

    # 2. ASCII 문자이면서 숫자로만 구성되어 있는지 검증
    # isascii(), isdigit() 활용
    if not (user_code.isascii() and user_code.isdigit()) :
        return {
            'result' : 'fail',
            'msg' : '잘못된 회원 코드입니다.'
        }

    # 3. 위 조건을 충족하지 못하면 실패 응답 반환
    # result : fail
    # msg : 잘못된 회원 코드입니다.

    try:
        # 4. user_code를 정수형으로 변환
        user_code = int(user_code)
    except ValueError :
        return {
            'result' : 'fail',
            'msg' : '잘못된 회원 코드입니다.'
        }

    # 5. user_code가 1보다 작은 경우 실패 응답 반환
    # result : fail
    # msg : 잘못된 회원 코드입니다.
    if user_code < 1 :
        return {
            'result' : 'fail',
            'msg' : '잘못된 회원 코드입니다.'
        }

    if data.get('userState') == '정상':
        user_after = 'ACTIVE'
    elif data.get('userState') == '이용 제한':
        user_after = 'SUSPENDED'
    else:
        return {
            'result' : 'fail',
            'msg' : '잘못된 회원 상태입니다.'
        }

    reason = data.get('restrictionReason', '')

    # 1. reason이 문자열인지 검증
    # isinstance() 활용
    # 문자열이 아닌 경우 실패 응답 반환
    if not isinstance(reason, str) :
        return {
            'result' : 'fail',
            'msg' : '상태 변경 사유를 입력해주세요.'
        }

    # 2. reason의 앞뒤 공백 제거
    # strip() 결과를 reason에 다시 저장
    reason = reason.strip()

    # 3. reason이 빈 문자열인지 검증
    # 실패 응답 반환
    # result : fail
    # msg : 상태 변경 사유를 입력해 주세요. 
    if reason == '' :
        return {
            'result' : 'fail',
            'msg' : '상태 변경 사유를 입력해주세요.'
        } 

    today = datetime.now()

    try:
        sql_user_before = text('''
            select user_status 
            from users
            where user_code = :user_code
            for update
        ''')

        user = session.execute(sql_user_before, {
            'user_code' : user_code
        }).mappings().fetchone()

        if user is None:
            session.rollback()

            return {
                'result' : 'fail',
                'msg' : '존재하지 않는 회원입니다.'
            }

        user_before = user['user_status']
        
        if user_before == user_after:
            session.rollback()

            return {
                'result' : 'fail',
                'msg' : '현재 회원 상태와 동일합니다.'
            }

        sql_user_update = text('''
            update users
            set user_status = :user_after
            where user_code = :user_code
        ''')

        session.execute(sql_user_update, {
            'user_after' : user_after,
            'user_code' : user_code
        })

        sql_user_insert = text('''
            insert into user_status_history
                (user_code,
                history_created_at,
                history_status_before,
                history_status_after,
                history_reason)
            values
                (:user_code,
                :today,
                :user_before,
                :user_after,
                :reason)
        ''')

        session.execute(sql_user_insert, {
            'user_code' : user_code,
            'today' : today,
            'user_before' : user_before,
            'user_after' : user_after,
            'reason' : reason
        })

        session.commit()
    except SQLAlchemyError as e :
        session.rollback()
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='회원 상태 수정 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )
    
    return {
        'result' : 'success'
    }

# 관리자 게시글 및 신고 목록 조회
# 검색, 유형·상태 필터링, 정렬 및 페이징 처리
@router.get("/admin/boards")
def admin_boards_list(
    request: Request,
    tab: str = 'posts',
    session: Session = Depends(get_session),
    postsPage: int = 1,
    reportsPage: int = 1
):

    # tab 유효성 검증
    # 잘못된 탭 요청은 기본 게시글 탭으로 처리
    if tab != 'posts' and tab != 'reports':
        tab = 'posts'

    query = request.query_params.get('query', '')
    boardType = request.query_params.get('boardType', '전체')
    status = request.query_params.get('status', '전체')
    sort = request.query_params.get('sort', '최신순')

    # 1. 검색어 앞뒤 공백 제거
    query = query.strip()

    # 2. 게시판 유형 유효성 검증
    # 허용된 게시판 유형이 아니면 '전체'로 변경
    boardTypes = ['전체', '자유게시판', '여행 후기', '계획 공유']

    if boardType not in boardTypes :
        boardType = '전체'

    # 3. 탭별 처리 상태 유효성 검증
    # tab이 posts인 경우 게시글 상태 검증
    # tab이 reports인 경우 신고 상태 검증
    # 각각 허용되지 않은 상태는 '전체'로 변경
    if tab == 'posts' :
        statusTypes = ['전체', '공개', '비공개']

        if status not in statusTypes :
            status = '전체'

    elif tab == 'reports' :
        statusTypes = ['전체', '처리 전', '처리 완료']

        if status not in statusTypes :
            status = '전체'

    # 4. 정렬 조건 유효성 검증
    # 허용된 정렬 조건이 아니면 '최신순'으로 변경
    sortTypes = ['최신순', '오래된 순']

    if sort not in sortTypes :
        sort = '최신순'

    try:
        # 게시글 관리 목록 조회
        if tab == 'posts':

            # 게시판 유형 조건 변환
            # 1. 기존 board_type 변환
            if boardType == '자유게시판':
                board_type = 'FREE'
            elif boardType == '여행 후기':
                board_type = 'REVIEW'
            elif boardType == '계획 공유':
                board_type = 'PLAN'
            else:
                board_type = 'ALL'

            # 게시글 공개 상태 조건 변환
            # 2. 기존 board_private 변환
            if status == '공개':
                board_private = 0
            elif status == '비공개':
                board_private = 1
            else:
                board_private = -1

            # 게시글 정렬 방향 설정
            # 3. 기존 board_sort 변환
            if sort == '오래된 순':
                board_sort = 'asc'
            else:
                board_sort = 'desc'

            # 검색 조건에 해당하는 전체 게시글 수 조회
            # 4. 기존 sql_posts_cnt 및 COUNT 실행
            # 전체 게시글 수 조회
            sql_posts_cnt = text('''
                select count(*) as postsCnt
                from board_posts as bp
                join users as u
                on bp.user_code = u.user_code
                where bp.board_title like :query
                and (:board_type = 'ALL' or bp.board_type = :board_type)
                and (:board_private = -1 or bp.board_private = :board_private)
            ''')

            posts_cnt = session.execute(sql_posts_cnt, {
                'query': f'%{query}%',
                'board_type': board_type,
                'board_private': board_private
            }).mappings().fetchone()

            # 전체 페이지 수 계산
            # 5. 기존 posts_page_count, posts_total_page 계산
            posts_page_count = posts_cnt['postsCnt']
            posts_total_page = int(posts_page_count / 5)

            if posts_page_count % 5 != 0:
                posts_total_page += 1

            # 요청 페이지 범위 보정
            # 6. postsPage 범위 검증
            # 전체 게시글이 0건인 경우 → postsPage = 1
            # 요청 페이지가 1보다 작은 경우 → postsPage = 1
            # 요청 페이지가 전체 페이지보다 큰 경우
            # → postsPage = posts_total_page
            if posts_page_count == 0 :
                postsPage = 1
            elif postsPage < 1:
                postsPage = 1
            elif postsPage > posts_total_page :
                postsPage = posts_total_page

            # 페이지별 조회 시작 위치 계산
            # 7. posts_page_view 계산
            posts_page_view = (postsPage * 5) - 5

            # 게시글 목록 조회
            # 8. 기존 sql_posts 및 목록 조회 실행
            sql_posts = text(f'''
                select 
                    bp.board_code,
                    bp.board_title,
                    bp.board_type,
                    u.user_nickname,
                    bp.board_created_at,
                    bp.board_private
                from board_posts as bp
                join users as u
                on bp.user_code = u.user_code
                where bp.board_title like :query
                and (:board_type = 'ALL' or bp.board_type = :board_type)
                and (:board_private = -1 or bp.board_private = :board_private)
                order by bp.board_created_at {board_sort}, bp.board_code {board_sort}
                limit :posts_page_view, 5
            ''')

            posts = session.execute(sql_posts, {
                'query': f'%{query}%',
                'board_type': board_type,
                'board_private': board_private,
                'posts_page_view': posts_page_view,
            }).mappings().fetchall()

        #신고 관리 목록 조회
        else:
            # 게시판 유형 조건 변환
            # 1. 기존 board_type 변환
            if boardType == '자유게시판':
                board_type = 'FREE'
            elif boardType == '여행 후기':
                board_type = 'REVIEW'
            elif boardType == '계획 공유':
                board_type = 'PLAN'
            else:
                board_type = 'ALL'

            # 신고 처리 상태 조건 변환
            # 2. 기존 report_status 변환
            if status == '처리 전':
                report_status = 0
            elif status == '처리 완료':
                report_status = 1
            else:
                report_status = -1

            # 신고 정렬 방향 설정
            # 3. 기존 report_sort 변환
            if sort == '오래된 순':
                report_sort = 'asc'
            else:
                report_sort = 'desc'

            # 검색 조건에 해당하는 전체 신고 수 조회
            # 4. 기존 sql_reports_cnt 및 COUNT 실행
            sql_reports_cnt = text('''
                select count(*) as reportsCnt
                from board_reports as br
                join board_posts as bp
                on br.board_code = bp.board_code
                join users as u
                on br.user_code = u.user_code
                where (bp.board_title like :query
                    or br.report_reason like :query)
                and (:board_type = 'ALL' or bp.board_type = :board_type)
                and (:report_status = -1 or br.board_report_status = :report_status)
            ''')

            reports_cnt = session.execute(sql_reports_cnt, {
                'query': f'%{query}%',
                'board_type': board_type,
                'report_status': report_status
            }).mappings().fetchone()

            # 전체 페이지 수 계산
            # 5. reports_page_count, reports_total_page 계산
            reports_page_count = reports_cnt['reportsCnt']
            reports_total_page = int(reports_page_count / 5)

            if reports_page_count % 5 != 0:
                reports_total_page += 1

            # 요청 페이지 범위 보정
            # 6. reportsPage 범위 검증
            # 전체 신고가 0건인 경우
            # 요청 페이지가 1보다 작은 경우
            # 요청 페이지가 전체 페이지보다 큰 경우
            if reports_page_count == 0 :
                reportsPage = 1
            elif reportsPage < 1:
                reportsPage = 1
            elif reportsPage > reports_total_page :
                reportsPage = reports_total_page

            # 페이지별 조회 시작 위치 계산
            # 7. reports_page_view 계산
            reports_page_view = (reportsPage * 5) - 5

            # 신고 목록 조회
            # 8. 기존 sql_reports 및 목록 조회 실행
            sql_reports = text(f'''
                select 
                    br.report_code, 
                    bp.board_title, 
                    bp.board_type, 
                    u.user_nickname,
                    br.report_reason,
                    br.board_report_created_at,
                    br.board_report_status
                from board_reports as br
                join board_posts as bp
                on br.board_code = bp.board_code
                join users as u
                on br.user_code = u.user_code
                where (bp.board_title like :query
                    or br.report_reason like :query)
                and (:board_type = 'ALL' or bp.board_type = :board_type)
                and (:report_status = -1 or br.board_report_status = :report_status)
                order by br.board_report_created_at {report_sort}, br.report_code {report_sort}
                limit :reports_page_view, 5
            ''')

            reports = session.execute(sql_reports, {
                'query': f'%{query}%',
                'board_type': board_type,
                'report_status': report_status,
                'reports_page_view': reports_page_view
            }).mappings().fetchall()
    except SQLAlchemyError as e :
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='게시글 및 신고 목록 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )
    
    if tab == 'posts' :
        # 게시글 목록 화면 반환
        # 9. 기존 TemplateResponse 반환
        return templates.TemplateResponse(
            request, "pages/admin/boards/list.html", {
                'posts': posts,
                'postsPage': postsPage,
                'posts_total_page': posts_total_page,
                'query': query,
                'boardType': boardType,
                'status': status,
                'sort': sort
            }
        )
    else :
        # 신고 목록 화면 반환
        # 9. 기존 TemplateResponse 반환
        return templates.TemplateResponse(
            request, "pages/admin/boards/list.html", {
                'reports': reports,
                'reportsPage': reportsPage,
                'reports_total_page': reports_total_page,
                'query': query,
                'boardType': boardType,
                'status': status,
                'sort': sort
            }
        )

@router.post('/admin/boards/posts/update')
async def admin_boards_posts_update(
    request: Request,
    session: Session = Depends(get_session)
):

    try:
        # 1. 기존 JSON 요청 데이터 수신
        data = await request.json()

    except ValueError:
        # 2. JSON 파싱 실패 시 실패 응답 반환
        # result : fail
        # msg : 잘못된 요청 데이터입니다.
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    # 3. data가 dict 타입이 아닌 경우 검증
    # isinstance() 활용
    if not isinstance(data, dict) :
        # 4. 실패 응답 반환
        # result : fail
        # msg : 잘못된 요청 데이터입니다.
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    boardCodes = data.get('boardCodes', [])

    # 1. boardCodes가 list 타입인지 검증
    # isinstance() 활용
    if not isinstance(boardCodes, list) :
        # 2. list 타입이 아닌 경우 실패 응답 반환
        # result : fail
        # msg : 잘못된 게시글 선택 정보입니다.
        return {
            'result': 'fail',
            'msg': '잘못된 게시글 선택 정보입니다.'
        }    

    if len(boardCodes) == 0:
        return {
            'result': 'fail',
            'msg': '선택된 게시글이 없습니다.'
        }

    # 1. for문을 활용하여 boardCodes 내부의 값 검증
    for i in boardCodes:
        # 2. i가 정확히 int 타입인지 검증
        # type(i) 활용
        # 3. i가 1보다 작은지 검증
        if type(i) != int or i < 1:
            # 4. 위 조건 중 하나라도 해당하면 실패 응답 반환
            # result : fail
            # msg : 잘못된 게시글 코드입니다.
            return {
                'result' : 'fail',
                'msg' : '잘못된 게시글 코드입니다.'
            }


    # 1. 중복 제거를 위한 빈 리스트 선언
    isDuplicate = []

    # 2. for문으로 boardCodes 순회
    for i in boardCodes :
        # 3. 새로운 리스트에 해당 코드가 없는 경우
        if i not in isDuplicate :
            # 4. append()를 활용하여 추가
            isDuplicate.append(i)

    # 5. 중복이 제거된 리스트를 boardCodes에 재할당
    boardCodes = isDuplicate

    try:
        # 1. 게시글 존재 여부 확인을 위한 SELECT SQL 선언
        # board_posts 테이블
        # board_code 조회
        # where board_code = :i
        # for update 활용
        sql_select = text('''
            select board_code
            from board_posts
            where board_code = :i
            for update
        ''')

        # 2. for문으로 boardCodes 순회
        for i in boardCodes :
            # 3. session.execute()를 활용하여 게시글 조회
            # mappings().fetchone() 활용
            isCode = session.execute(sql_select, {
                'i' : i
            }).mappings().fetchone()

            # 4. 조회 결과가 None인 경우
                # session.rollback()
                # 실패 응답 반환
                # result : fail
                # msg : 존재하지 않는 게시글이 포함되어 있습니다.
            if isCode is None :
                session.rollback()
                return {
                    'result' : 'fail',
                    'msg' : '존재하지 않는 게시글이 포함되어 있습니다.'
                }

        sql_update = text('''
            update board_posts
            set board_private = 1
            where board_code = :i
        ''')

        for i in boardCodes:
            session.execute(sql_update, {
                'i': i
            })

        session.commit()
    except SQLAlchemyError as e :
        session.rollback()
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='게시글 비공개 처리 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )
    
    return {'result': 'success'}

@router.post('/admin/boards/posts/unhide')
async def admin_boards_posts_unhide(
    request: Request,
    session: Session = Depends(get_session)
):


    try:
        # 1. 기존 JSON 요청 데이터 수신
        data = await request.json()

    except ValueError:
        # 2. JSON 파싱 실패 시 실패 응답 반환
        # result : fail
        # msg : 잘못된 요청 데이터입니다.
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    # 3. data가 dict 타입이 아닌 경우 검증
    # isinstance() 활용
    if not isinstance(data, dict) :
        # 4. 실패 응답 반환
        # result : fail
        # msg : 잘못된 요청 데이터입니다.
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    boardCodes = data.get('boardCodes', [])

    # 1. boardCodes가 list 타입인지 검증
    # isinstance() 활용
    if not isinstance(boardCodes, list) :
        # 2. list 타입이 아닌 경우 실패 응답 반환
        # result : fail
        # msg : 잘못된 게시글 선택 정보입니다.
        return {
            'result': 'fail',
            'msg': '잘못된 게시글 선택 정보입니다.'
        }    

    if len(boardCodes) == 0:
        return {
            'result': 'fail',
            'msg': '선택된 게시글이 없습니다.'
        }

    # 1. for문을 활용하여 boardCodes 내부의 값 검증
    for i in boardCodes:
        # 2. i가 정확히 int 타입인지 검증
        # type(i) 활용
        # 3. i가 1보다 작은지 검증
        if type(i) != int or i < 1:
            # 4. 위 조건 중 하나라도 해당하면 실패 응답 반환
            # result : fail
            # msg : 잘못된 게시글 코드입니다.
            return {
                'result' : 'fail',
                'msg' : '잘못된 게시글 코드입니다.'
            }


    # 1. 중복 제거를 위한 빈 리스트 선언
    isDuplicate = []

    # 2. for문으로 boardCodes 순회
    for i in boardCodes :
        # 3. 새로운 리스트에 해당 코드가 없는 경우
        if i not in isDuplicate :
            # 4. append()를 활용하여 추가
            isDuplicate.append(i)

    # 5. 중복이 제거된 리스트를 boardCodes에 재할당
    boardCodes = isDuplicate

    try:
        # 1. 게시글 존재 여부 확인을 위한 SELECT SQL 선언
        # board_posts 테이블
        # board_code 조회
        # where board_code = :i
        # for update 활용
        sql_select = text('''
            select board_code
            from board_posts
            where board_code = :i
            for update
        ''')

        # 2. for문으로 boardCodes 순회
        for i in boardCodes :
            # 3. session.execute()를 활용하여 게시글 조회
            # mappings().fetchone() 활용
            isCode = session.execute(sql_select, {
                'i' : i
            }).mappings().fetchone()

            # 4. 조회 결과가 None인 경우
                # session.rollback()
                # 실패 응답 반환
                # result : fail
                # msg : 존재하지 않는 게시글이 포함되어 있습니다.
            if isCode is None :
                session.rollback()
                return {
                    'result' : 'fail',
                    'msg' : '존재하지 않는 게시글이 포함되어 있습니다.'
                }

        sql_update = text('''
            update board_posts
            set board_private = 0
            where board_code = :i
        ''')

        for i in boardCodes:
            session.execute(sql_update, {
                'i': i
            })

        session.commit()
    except SQLAlchemyError as e :
        session.rollback()
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='게시글 공개 처리 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )
    
    return {'result': 'success'}
    
    
@router.post('/admin/boards/posts/delete')
async def admin_boards_posts_delete(
    request: Request,
    session: Session = Depends(get_session)
):

    try:
        # 1. 기존 JSON 요청 데이터 수신
        data = await request.json()

    except ValueError:
        # 2. JSON 파싱 실패 시 실패 응답 반환
        # result : fail
        # msg : 잘못된 요청 데이터입니다.
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    # 3. data가 dict 타입이 아닌 경우 검증
    # isinstance() 활용
    if not isinstance(data, dict) :
        # 4. 실패 응답 반환
        # result : fail
        # msg : 잘못된 요청 데이터입니다.
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    boardCodes = data.get('boardCodes', [])

    # 1. boardCodes가 list 타입인지 검증
    # isinstance() 활용
    if not isinstance(boardCodes, list) :
        # 2. list 타입이 아닌 경우 실패 응답 반환
        # result : fail
        # msg : 잘못된 게시글 선택 정보입니다.
        return {
            'result': 'fail',
            'msg': '잘못된 게시글 선택 정보입니다.'
        }    

    if len(boardCodes) == 0:
        return {
            'result': 'fail',
            'msg': '선택된 게시글이 없습니다.'
        }

    # 1. for문을 활용하여 boardCodes 내부의 값 검증
    for i in boardCodes:
        # 2. i가 정확히 int 타입인지 검증
        # type(i) 활용
        # 3. i가 1보다 작은지 검증
        if type(i) != int or i < 1:
            # 4. 위 조건 중 하나라도 해당하면 실패 응답 반환
            # result : fail
            # msg : 잘못된 게시글 코드입니다.
            return {
                'result' : 'fail',
                'msg' : '잘못된 게시글 코드입니다.'
            }


    # 1. 중복 제거를 위한 빈 리스트 선언
    isDuplicate = []

    # 2. for문으로 boardCodes 순회
    for i in boardCodes :
        # 3. 새로운 리스트에 해당 코드가 없는 경우
        if i not in isDuplicate :
            # 4. append()를 활용하여 추가
            isDuplicate.append(i)

    # 5. 중복이 제거된 리스트를 boardCodes에 재할당
    boardCodes = isDuplicate

    try:
        # 1. 게시글 존재 여부 확인을 위한 SELECT SQL 선언
        # board_posts 테이블
        # board_code 조회
        # where board_code = :i
        # for update 활용
        sql_select = text('''
            select board_code
            from board_posts
            where board_code = :i
            for update
        ''')

        # 1. 게시글 북마크 삭제 SQL 선언
        sql_del_bookmark = text('''
            delete from board_bookmarks
            where board_code = :i
        ''')

        # 2. 게시글 추천·비추천 삭제 SQL 선언
        sql_del_reaction = text('''
            delete from board_reactions
            where board_code = :i
        ''')

        # 3. 게시글 신고 내역 삭제 SQL 선언
        sql_del_reports = text('''
            delete from board_reports
            where board_code = :i
        ''')

        # 4. 게시글 임시저장 삭제 SQL 선언
        sql_del_drafts = text('''
            delete from board_drafts
            where board_code = :i
        ''')

        # 삭제 가능한 댓글 조회 SQL
        sql_select_comments = text('''
            -- 1. 댓글 고유 코드 조회
            select board_comment_code

            -- 2. board_comments 테이블 및 별칭 bc
            from board_comments as bc

            -- 3. 삭제 대상 게시글 조건
            where board_code = :i

            -- 4. NOT EXISTS 활용
            -- 자신을 부모 댓글로 참조하는
            -- 하위 댓글이 존재하지 않는 경우만 조회
            and not exists (
                select *
                from board_comments as child
                where bc.board_comment_code = child.board_parent_comment_code
            )
        ''')

        sql_del_comments = text('''
            -- 1. board_comments 테이블 삭제
            delete from board_comments

            -- 2. 댓글 고유 코드 조건
            where board_code = :i

            -- 3. 삭제 대상 게시글 코드 조건
            and board_comment_code = :comment_code
        ''')

        sql_count_comments = text('''
            -- 1. count(*) 활용
            -- 별칭 commentsCnt 사용
            select count(*) as commentsCnt

            -- 2. board_comments 테이블 조회
            from board_comments

            -- 3. board_code = :i 조건
            where board_code = :i
        ''')

        sql_del_files = text('''
            -- 1. board_files 테이블 삭제
            delete from board_files

            -- 2. board_code = :i 조건
            where board_code = :i
        ''')

        # 2. for문으로 boardCodes 순회
        for i in boardCodes :
            # 3. session.execute()를 활용하여 게시글 조회
            # mappings().fetchone() 활용
            isCode = session.execute(sql_select, {
                'i' : i
            }).mappings().fetchone()

            # 4. 조회 결과가 None인 경우
                # session.rollback()
                # 실패 응답 반환
                # result : fail
                # msg : 존재하지 않는 게시글이 포함되어 있습니다.
            if isCode is None :
                session.rollback()
                return {
                    'result' : 'fail',
                    'msg' : '존재하지 않는 게시글이 포함되어 있습니다.'
                }

        for i in boardCodes :
            session.execute(sql_del_bookmark, {
                'i' : i
            })
            session.execute(sql_del_reaction, {
                'i' : i
            })
            session.execute(sql_del_reports, {
                'i' : i
            })
            session.execute(sql_del_drafts, {
                'i' : i
            })
            session.execute(sql_del_files, {
                'i' : i
            })

        # ★ 댓글 삭제 로직 추가 ★

        # 1. for문으로 boardCodes 순회
        for i in boardCodes :

            # 2. while True 활용
            while(True) :

                # 3. sql_select_comments 실행
                # mappings().fetchall() 활용
                # 조회 결과를 comments 변수에 저장
                comments = session.execute(sql_select_comments,{
                    'i' : i
                }).mappings().fetchall()

                # 4. comments의 길이가 0인 경우
                # break 활용
                if len(comments) == 0:
                    break

                # 5. for문으로 comments 순회
                for comment_code in comments :

                    # 6. sql_del_comments 실행
                    # 바인딩 변수 2개 전달
                    # i : 현재 게시글 코드
                    # comment_code : 현재 댓글 고유 코드
                    session.execute(sql_del_comments, {
                        'comment_code': comment_code['board_comment_code'],
                        'i' : i
                    })

            commentsCnt = session.execute(sql_count_comments, {
                'i' : i
            }).mappings().fetchone()

            if commentsCnt['commentsCnt'] > 0 :
                session.rollback()

                return {
                    'result' : 'fail',
                    'msg' : '댓글 참조 관계로 인해 게시글을 삭제할 수 없습니다.'
                }

        sql_delete = text('''
            delete from board_posts
            where board_code = :i
        ''')

        for i in boardCodes:
            session.execute(sql_delete, {
                'i': i
            })

        session.commit()
    except SQLAlchemyError as e :
        session.rollback()
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='게시글 삭제 처리 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )
    
    return {'result': 'success'}

@router.get('/admin/boards/detail')
def admin_boards_detail(
    request: Request,
    board_code: int,
    session: Session = Depends(get_session)
):
    try :
        # 1. 게시글 상세정보 조회
        # board_posts와 users만 JOIN
        # board_code를 기준으로 조회
        # 조회 결과는 board_detail 변수에 저장
        sql = text('''
            select 
                bp.board_code,
                bp.board_title,
                bp.board_type,
                bp.board_private,
                bp.board_content,
                us.user_nickname
            from board_posts as bp
            join users as us
            on (bp.user_code = us.user_code)
            where bp.board_code = :board_code
        ''')

        board_detail = session.execute(sql,{
            'board_code' : board_code
        }).mappings().fetchone()

        # 2. 게시글 존재 여부 확인
        # board_detail이 None이라면 HTTPException 404
        if board_detail is None :
            raise HTTPException(
                status_code=404,
                detail='게시글이 존재하지 않습니다.'
            )

        # 3. 게시글 첨부 이미지 조회
        # 앞서 작성한 sql_board_files 코드 그대로 활용
        sql_board_files = text('''
            select board_file 
            from board_files
            where board_code = :board_code
            and lower(board_file) regexp '[.](jpg|jpeg|png|gif|webp)$'
            order by board_file_code asc
        ''')

        board_files = session.execute(sql_board_files,{
            'board_code' : board_code
        }).mappings().fetchall()

    except SQLAlchemyError as e :
        # MariaDB 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='게시글 상세 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    # 4. TemplateResponse 반환
    return templates.TemplateResponse(request, "pages/admin/boards/detail.html", {
        'board_detail' : board_detail,
        'board_files' : board_files
    })

@router.get('/admin/reports/detail')
def admin_reports_detail(
    request: Request,
    report_code: int,
    session: Session = Depends(get_session)
):
    try :
        # 1. 신고 상세정보 조회
        # board_reports를 기준으로 board_posts JOIN
        # 게시글 작성자 정보를 가져오기 위해 users JOIN
        # report_code를 기준으로 조회
        # 조회 결과는 report_detail 변수에 저장
        sql = text('''
            select 
                bp.board_code,
                bp.board_title,
                bp.board_type,
                bp.board_private,
                bp.board_content,
                br.report_code,
                us.user_nickname
            from board_reports as br
            join board_posts as bp on (br.board_code = bp.board_code)
            join users as us on (bp.user_code = us.user_code)
            where br.report_code = :report_code
        ''')

        report_detail = session.execute(sql, {
            'report_code' : report_code
        }).mappings().fetchone()

        # 2. 신고 존재 여부 확인
        # report_detail이 None이라면 HTTPException 404
        if report_detail is None :
            raise HTTPException(
                status_code=404,
                detail='해당 글의 신고 내역이 존재하지 않습니다.'
            )

        # 3. 신고 대상 게시글의 board_code 가져오기
        board_code = report_detail['board_code']

        # 4. 해당 게시글의 전체 신고 내역 조회
        # 조회 결과는 reports 변수에 저장
        sql_report = text('''
            select 
                report_code,
                report_reason,
                board_report_created_at,
                board_report_status
            from board_reports
            where board_code = :board_code
            order by board_report_created_at desc, report_code desc
        ''')

        reports = session.execute(sql_report,{
            'board_code' : board_code
        }).mappings().fetchall()

        # 5. 해당 게시글의 첨부 이미지 조회
        # 기존 sql_board_files 코드 활용
        sql_board_files = text('''
            select board_file
            from board_files
            where board_code = :board_code
            and lower(board_file) regexp '[.](jpg|jpeg|png|gif|webp)$'
            order by board_file_code asc
        ''')

        board_files = session.execute(sql_board_files,{
            'board_code' : board_code
        }).mappings().fetchall()

    except SQLAlchemyError as e :
        # MariaDB 오류 로그 출력
        # HTTPException 503 처리
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='신고글 상세 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )
    
    # 6. TemplateResponse 반환
    return templates.TemplateResponse(request, "pages/admin/boards/report_detail.html", {
        'report_detail' : report_detail,
        'reports' : reports,
        'board_files' : board_files
    })

@router.post('/admin/reports/status')
async def admin_board_reports_status(
    request:Request,
    session: Session = Depends(get_session)
):

    # 1. try문을 활용하여 JSON 요청 데이터 수신
    try:
        data = await request.json()
    # 2. except ValueError 활용

        # 3. 실패 응답 반환
        # result : fail
        # msg : 잘못된 요청 데이터입니다.    
    except ValueError :
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    # ★ 이 위치에 추가 ★
    # 1. isinstance()를 활용하여 data가 dict 타입인지 검증
    if not isinstance(data, dict) :
        # 2. dict 타입이 아닌 경우 실패 응답 반환
        # result : fail
        # msg : 잘못된 요청 데이터입니다.
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }
    
    report_code = data.get('reportCode')

    # 1. report_code가 None인지 확인
    # 2. report_code가 숫자로 구성된 문자열인지 확인
    # isdigit() 활용
    if not isinstance(report_code, str) or not report_code.isascii() or not report_code.isdigit():
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 신고번호입니다.'
        }

    # 1. try문 활용
        # 2. report_code를 int로 변환
    try :
        report_code = int(report_code)
    # 3. except ValueError 활용
        # 4. 실패 응답 반환
        # result : fail
        # msg : 유효하지 않은 신고번호입니다.
    except ValueError :
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 신고번호입니다.'
        }

    # 4. report_code가 1보다 작은지 확인
    if report_code < 1 :
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 신고번호입니다.'
        }
    # 기존 신고번호 유효성 검증 유지

    try:
        # 1. 기존 신고 정보 SELECT (FOR UPDATE)
        sql_report = text('''
            select board_report_status 
            from board_reports
            where report_code = :report_code
            for update
        ''')

        report = session.execute(sql_report,{
            'report_code' : report_code
        }).mappings().fetchone()

        # 2. 신고가 존재하지 않는 경우
        # session.rollback() 후 기존 fail 반환
        if report is None :
            session.rollback()
            return {
                'result' : 'fail',
                'msg' : '해당 신고 내역이 존재하지 않습니다.'
            }
        
        # 3. 이미 처리 전 상태인 경우
        # session.rollback() 후 기존 fail 반환
        if report['board_report_status'] == 0 :
            session.rollback()
            return {
                'result' : 'fail',
                'msg' : '이미 처리 전 상태입니다.'
            }

        # 4. 기존 UPDATE 실행
        sql_report_update = text('''
            update board_reports
            set board_report_status = 0
            where report_code = :report_code
        ''')

        session.execute(sql_report_update,{
            'report_code' : report_code
        })

        # 5. session.commit()
        session.commit()

    except SQLAlchemyError as e:
        # 6. session.rollback()
        session.rollback()
        # 7. 기존 프로젝트 형식에 맞춰 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 8. HTTPException 503 반환을 위한 raise
        raise HTTPException(
            status_code=503,
            detail='신고 처리 상태 변경 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    # 기존 success 반환
    return {
        'result' : 'success',
        'msg' : '상태 변경이 완료되었습니다.'
    }

@router.post('/admin/reports/after')
async def admin_board_reports_after(
    request: Request,
    session: Session = Depends(get_session)
):
    try:
        data = await request.json()
    except ValueError :
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    if not isinstance(data, dict) :
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }
    
    report_code = data.get('reportCode')

    # 1. report_code가 None인지 확인
    # 2. report_code가 숫자로 구성된 문자열인지 확인
    # isdigit() 활용
    if not isinstance(report_code, str) or not report_code.isascii() or not report_code.isdigit():
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 신고번호입니다.'
        }

    try :
        report_code = int(report_code)
    except ValueError :
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 신고번호입니다.'
        }

    # 4. report_code가 1보다 작은지 확인
    if report_code < 1 :
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 신고번호입니다.'
        }
    
    try:
        # 1. 기존 신고 정보 SELECT (FOR UPDATE)
        sql_report = text('''
            select board_report_status 
            from board_reports
            where report_code = :report_code
            for update
        ''')

        report = session.execute(sql_report,{
            'report_code' : report_code
        }).mappings().fetchone()

        # 2. 신고가 존재하지 않는 경우
        # session.rollback() 후 기존 fail 반환
        if report is None :
            session.rollback()
            return {
                'result' : 'fail',
                'msg' : '해당 신고 내역이 존재하지 않습니다.'
            }
        
        # 3. 이미 처리 완료 상태인 경우
        # session.rollback() 후 기존 fail 반환
        if report['board_report_status'] == 1 :
            session.rollback()
            return {
                'result' : 'fail',
                'msg' : '이미 처리 완료 상태입니다.'
            }

        # 4. 기존 UPDATE 실행
        sql_report_update = text('''
            update board_reports
            set board_report_status = 1
            where report_code = :report_code
        ''')

        session.execute(sql_report_update,{
            'report_code' : report_code
        })

        # 5. session.commit()
        session.commit()

    except SQLAlchemyError as e:
        # 6. session.rollback()
        session.rollback()
        # 7. 기존 프로젝트 형식에 맞춰 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 8. HTTPException 503 반환을 위한 raise
        raise HTTPException(
            status_code=503,
            detail='신고 처리 상태 변경 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    # 9. success 반환
    return {
        'result' : 'success',
        'msg' : '상태 변경이 완료되었습니다.'
    }

@router.get("/admin/faq")
def admin_faq_list(
    request: Request,
    session: Session = Depends(get_session),
    faqsPage: int = 1):

    # 1. 기존 query에 strip() 추가
    query = request.query_params.get('query', '').strip()

    # 2. 기존 sort 수신 유지
    sort = request.query_params.get('sort', '최신순')

    # 3. 허용 가능한 정렬값 리스트 선언
    # 변수명 : sortTypes
    # 최신순, 오래된 순
    sortTypes = ['최신순', '오래된 순']

    # 4. sort가 sortTypes에 존재하지 않는 경우
        # sort = '최신순'
    if sort not in sortTypes :
        sort = '최신순'

    # 5. 기존 faq_sort 분기문 유지
    if sort == '오래된 순':
        faq_sort = 'asc'
    else:
        faq_sort = 'desc'

    # 1. try문 선언
    try:
        # 2. 기존 sql_faqs_cnt SQL을 try문 상단으로 이동
        # 3. sql_faqs_cnt에서 불필요한 order by 제거
        # f-string도 일반 문자열로 변경
        sql_faqs_cnt = text('''
            select count(*) as faqsCnt 
            from faq
            where (faq_title like :query or faq_content like :query)
        ''')

        # 4. 기존 faqs_cnt 조회 코드 유지
        faqs_cnt = session.execute(sql_faqs_cnt,{
            'query' : f'%{query}%'
        }).mappings().fetchone()

        # 5. 기존 faqs_page_count 계산 유지
        faqs_page_count = faqs_cnt['faqsCnt']
        faqs_total_page = int(faqs_page_count / 5)

        # 6. 기존 faqs_total_page 계산 유지
        # 7. 나머지가 존재하는 경우 페이지 수 1 증가
        if faqs_page_count % 5 != 0:
            faqs_total_page += 1

        # 1. faqs_total_page가 0인 경우
        if faqs_total_page == 0 :
            faqs_total_page = 1

        # 2. faqsPage가 1보다 작은 경우
        if faqsPage < 1 :
            faqsPage = 1

        # 3. faqsPage가 faqs_total_page보다 큰 경우
        if faqsPage > faqs_total_page :
            faqsPage = faqs_total_page

        # 4. 기존 faqs_page_view 계산 코드 이동
        faqs_page_view = (faqsPage * 5) - 5

        sql_faqs = text(f'''
            select 
                faq_code,
                faq_title
            from faq
            where (faq_title like :query or faq_content like :query)
            order by faq_code {faq_sort}
            limit :faqs_page_view, 5
        ''')

        faqs = session.execute(sql_faqs, {
            'faqs_page_view' : faqs_page_view,
            'query' : f'%{query}%'
        }).mappings().fetchall()

    # 1. except SQLAlchemyError as e 활용
    except SQLAlchemyError as e:
        # 2. 기존 프로젝트 형식의 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 3. raise HTTPException 활용
        # status_code : 503
        # detail : FAQ 목록 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.
        raise HTTPException(
            status_code=503,
            detail='FAQ 목록 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    return templates.TemplateResponse(request, "pages/admin/faq/list.html", {
        'faqs' : faqs,
        'faqsPage' : faqsPage,
        'faqs_total_page' : faqs_total_page,
        'query' : query,
        'sort' : sort
    })

@router.get("/admin/faq/detail")
def admin_faq_detail(
    request: Request,
    faq_code: int,
    session: Session = Depends(get_session)):

    # 1. faq_code가 1보다 작은지 검증
    if faq_code < 1 :
        # 2. HTTPException 활용
        # status_code : 400
        # detail : 유효하지 않은 FAQ 번호입니다.
        raise HTTPException(
            status_code=400,
            detail='유효하지 않은 FAQ 번호입니다.'
        )

    # 1. try문 선언
    try :
        # 2. FAQ 상세 조회 SQL 선언
        # 변수명 : sql_faq_detail
        sql_faq_detail = text('''
            select *
            from faq
            where faq_code = :faq_code
        ''')

        # 3. session.execute()를 활용하여 조회
        # 변수명 : faq_detail
        # mappings().fetchone() 활용
        faq_detail = session.execute(sql_faq_detail, {
            'faq_code' : faq_code
        }).mappings().fetchone()

        # 4. faq_detail이 None인 경우
        if faq_detail is None :
            # HTTPException 활용
            # status_code : 404
            # detail : 해당 FAQ가 존재하지 않습니다.
            raise HTTPException(
                status_code=404,
                detail='해당 FAQ가 존재하지 않습니다.'
            )
    # 1. except SQLAlchemyError as e 활용
    except SQLAlchemyError as e:
        # 2. 기존 프로젝트 형식에 맞춰 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 3. HTTPException 활용
        # status_code : 503
        # detail : FAQ 상세 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.
        raise HTTPException(
            status_code=503,
            detail='FAQ 상세 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    return templates.TemplateResponse(request, "pages/admin/faq/detail.html", {
        'faq_detail' : faq_detail
    })

@router.get("/admin/faq/write")
def admin_faq_write(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/write.html")

@router.post('/admin/faq/write/insert')
async def admin_faq_write_insert(
    request: Request,
    session: Session = Depends(get_session)
):

    # 1. try문을 활용하여 기존 JSON 요청 데이터 수신
    try:
        data = await request.json()
    # 2. except ValueError 활용
        # result : fail
        # msg : 잘못된 요청 데이터입니다.
    except ValueError :
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    # 3. isinstance()를 활용하여 data가 dict 타입인지 검증
    if not isinstance(data, dict) :
        # dict 타입이 아닌 경우
        # result : fail
        # msg : 잘못된 요청 데이터입니다.
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    # 4. 기존 faq_title, faq_answer 데이터 수신 유지
    faq_title = data.get('faqTitle', '')
    faq_answer = data.get('faqAnswer', '')

    # 1. faq_title이 str 타입인지 검증
    if type(faq_title) != str :
        # result : fail
        # msg : 유효하지 않은 FAQ 제목입니다.
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 FAQ 제목입니다.'
        }

    # 2. faq_answer가 str 타입인지 검증
    if type(faq_answer) != str :
        # result : fail
        # msg : 유효하지 않은 FAQ 답변입니다.
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 FAQ 답변입니다.'
        }

    # 3. faq_title 앞뒤 공백 제거
    faq_title = faq_title.strip()

    # 4. faq_answer 앞뒤 공백 제거
    faq_answer = faq_answer.strip()

    # 1. faq_title이 빈 문자열인지 검증
    if faq_title == '' :
        # result : fail
        # msg : FAQ 제목을 입력해주세요.
        return {
            'result' : 'fail',
            'msg' : 'FAQ 제목을 입력해주세요.'
        }

    # 2. faq_answer가 빈 문자열인지 검증
    if faq_answer == '' :
        # result : fail
        # msg : FAQ 답변을 입력해주세요.
        return {
            'result' : 'fail',
            'msg' : 'FAQ 답변을 입력해주세요.'
        }

    # 1. faq_title 길이가 200자를 초과하는지 검증
    if len(faq_title) > 200 :
        # result : fail
        # msg : FAQ 제목은 200자 이하로 입력해주세요.
        return {
            'result' : 'fail',
            'msg' : 'FAQ 제목은 200자 이하로 입력해주세요.'
        }

    # 2. try문 선언
    try :
        # 3. faq_title.encode('utf-8') 실행
        # 제목의 UTF-8 인코딩 가능 여부 검증
        faq_title.encode('utf-8')

        # 4. faq_answer.encode('utf-8') 길이가
        # 65535바이트를 초과하는지 검증
        if len(faq_answer.encode('utf-8')) > 65535 :
            # result : fail
            # msg : FAQ 답변 내용이 너무 깁니다.
            return {
                'result' : 'fail',
                'msg' : 'FAQ 답변 내용이 너무 깁니다.'
            } 

    # 5. except UnicodeEncodeError 활용
    except UnicodeEncodeError :
        # result : fail
        # msg : 유효하지 않은 FAQ 입력 내용입니다.
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 FAQ 입력 내용입니다.'
        }

    # 1. try문 선언
    try :
        # 2. 기존 sql_write_insert SQL 유지
        sql_write_insert = text('''
            insert into faq
            (faq_title, faq_content)
            values 
            (:faq_title, :faq_answer)
        ''')

        # 3. 기존 session.execute() 유지
        session.execute(sql_write_insert, {
            'faq_title' : faq_title,
            'faq_answer' : faq_answer
        }) 

        # 4. session.commit()
        session.commit()
    # 1. except SQLAlchemyError as e 활용
    except SQLAlchemyError as e:
        # 2. session.rollback()
        session.rollback()
        # 3. 기존 프로젝트 형식에 맞춰 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 4. raise HTTPException 활용
        # status_code : 503
        # detail : FAQ 등록 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.
        raise HTTPException(
            status_code=503,
            detail='FAQ 등록 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    return {
        'result' : 'success',
        'msg' : 'FAQ 등록이 정상적으로 완료되었습니다.'
    }

@router.post('/admin/faq/delete')
async def admin_faq_delete(
    request:Request,
    session: Session = Depends(get_session)
):

    # 1. try문을 활용하여 JSON 요청 데이터 수신
    try :
        data = await request.json()
    # 2. except ValueError 활용
        # result : fail
        # msg : 잘못된 요청 데이터입니다.
    except ValueError :
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    # 3. dict 타입 검증
        # result : fail
        # msg : 잘못된 요청 데이터입니다.
    if not isinstance(data, dict) :
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }
    
    # 4. 기존 faq_code 수신 유지
    faq_code = data.get('faqCode', '')

    # 1. faq_code가 str 타입인지 검증
    # isascii(), isdigit() 활용
    if not isinstance(faq_code, str) or not faq_code.isascii() or not faq_code.isdigit() :
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 FAQ 번호입니다.'
        }

    # 2. try문을 활용하여 int 타입으로 변환
    try :
        faq_code = int(faq_code)
    # 3. except ValueError 처리
    except ValueError :
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 FAQ 번호입니다.'
        }

    # 4. faq_code가 1보다 작은지 검증
    if faq_code < 1 :
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 FAQ 번호입니다.'
        }

    # 모든 실패 응답
    # result : fail
    # msg : 유효하지 않은 FAQ 번호입니다.    

    # 1. try문 선언
    try :
        # 2. FAQ 조회 SQL 선언
        sql_faq = text('''
            select faq_code
            from faq
            where faq_code = :faq_code
            for update
        ''')

        # 3. session.execute()를 활용하여 조회
        faq = session.execute(sql_faq, {
            'faq_code' : faq_code
        }).mappings().fetchone()

        # 4. faq가 None인 경우
        if faq is None :
            # session.rollback()
            # result : fail
            # msg : 해당 FAQ가 존재하지 않습니다.
            session.rollback()
            return {
                'result' : 'fail',
                'msg' : '해당 FAQ가 존재하지 않습니다.'
            }

        sql_delete = text('''
            delete from faq
            where faq_code = :faq_code
        ''')

        session.execute(sql_delete,{
            'faq_code' : faq_code
        })

        session.commit()

    # 1. except SQLAlchemyError as e 활용
    except SQLAlchemyError as e:
        # 2. session.rollback()
        session.rollback()
        # 3. 기존 프로젝트 형식에 맞춰 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 4. raise HTTPException 활용
        # status_code : 503
        # detail : FAQ 삭제 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.
        raise HTTPException(
            status_code=503,
            detail='FAQ 삭제 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    return {
        'result' : 'success',
        'msg' : 'FAQ 삭제가 정상적으로 완료되었습니다.'
    }

@router.get("/admin/faq/edit")
def admin_faq_edit(
    request: Request,
    faq_code:int,
    session: Session = Depends(get_session)
    ):

    # 1. faq_code가 1보다 작은지 검증
    if faq_code < 1 :
        # HTTPException 활용
        # status_code : 400
        # detail : 유효하지 않은 FAQ 번호입니다.
        raise HTTPException(
            status_code=400,
            detail='유효하지 않은 FAQ 번호입니다.'
        )

    # 2. try문 선언
    try:

        # 3. 기존 sql_faqs SQL 유지
        sql_faqs = text('''
            select * from faq
            where faq_code = :faq_code
        ''')

        # 4. 기존 faq 조회 코드 유지
        faq = session.execute(sql_faqs, {
            'faq_code' : faq_code
        }).mappings().fetchone()

        # 5. faq가 None인 경우
        if faq is None :
            # HTTPException 활용
            # status_code : 404
            # detail : 해당 FAQ가 존재하지 않습니다.
            raise HTTPException(
                status_code=404,
                detail='해당 FAQ가 존재하지 않습니다.'
            )

    # 6. except SQLAlchemyError as e 활용
    except SQLAlchemyError as e:
        # 7. 기존 프로젝트 형식의 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 8. HTTPException 활용
        # status_code : 503
        # detail : FAQ 수정 정보 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.
        raise HTTPException(
            status_code=503,
            detail='FAQ 수정 정보 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    # 9. 기존 TemplateResponse 유지
    # try-except 외부에 작성
    return templates.TemplateResponse(request, "pages/admin/faq/edit.html", {
        'faq' : faq
    })

@router.post('/admin/faq/edit/done')
async def admin_faq_edit_done(
    request: Request,
    session: Session = Depends(get_session)
):

    # 1. JSON 요청 데이터 수신 및 ValueError 처리
    try :
        data = await request.json()
    except ValueError :
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    # 2. dict 타입 검증
    if not isinstance(data,dict) :
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }
    
    # 3. 기존 요청 데이터 수신
    faq_code = data.get('faqCode', '')
    faq_title = data.get('faqTitle', '')
    faq_answer = data.get('faqAnswer', '')

    # 4. 제목 및 답변 str 타입 검증
    if not isinstance(faq_title, str) or not isinstance(faq_answer, str) :
        return {
            'result' : 'fail',
            'msg' : '제목 또는 답변이 유효하지 않은 형식입니다.'
        }

    # 5. 제목 및 답변 앞뒤 공백 제거
    faq_title = faq_title.strip()
    faq_answer = faq_answer.strip()

    # 6. 제목 및 답변 빈 문자열 검증
    if faq_title == '' or faq_answer == '' :
        return {
            'result' : 'fail',
            'msg' : '제목 또는 답변을 입력해주세요.'
        }

    # 7. 제목 최대 200자 검증
    if len(faq_title) > 200:
        return {
            'result' : 'fail',
            'msg' : '제목이 너무 깁니다.'
        } 

    # 8. try문을 활용한 제목 인코딩 검증
    # faq_title.encode('utf-8')
    try :
        faq_title.encode('utf-8')

        # 9. 답변 최대 65535바이트 검증
        if len(faq_answer.encode('utf-8')) > 65535 :
            return {
                'result' : 'fail',
                'msg' : 'FAQ 답변 내용이 너무 깁니다.'
            } 

    # 10. except UnicodeEncodeError 처리
    except UnicodeEncodeError :
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 FAQ 입력 내용입니다.'
        }  

    # 1. faq_code가 str 타입인지 검증
    # isascii(), isdigit() 활용
    if not isinstance(faq_code, str) or not faq_code.isascii() or not faq_code.isdigit() :
        # result : fail
        # msg : 유효하지 않은 FAQ 번호입니다.
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 FAQ 번호입니다.'
        }

    # 2. try문을 활용하여 int 타입으로 변환
    try :
        faq_code = int(faq_code)
    # 3. except ValueError 처리
    except ValueError :
        # result : fail
        # msg : 유효하지 않은 FAQ 번호입니다.
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 FAQ 번호입니다.'
        }

    # 4. faq_code가 1보다 작은지 검증
    if faq_code < 1 :
        # result : fail
        # msg : 유효하지 않은 FAQ 번호입니다.
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 FAQ 번호입니다.'
        }

    # 1. try문 선언
    try:
        # 2. FAQ 조회 SQL 선언
        # 변수명 : sql_faq
        sql_faq = text('''
            select 
                faq_title,
                faq_content
            from faq
            where faq_code = :faq_code
            for update
        ''')

        # 3. session.execute()를 활용하여 조회
        # 변수명 : faq
        # mappings().fetchone() 활용
        faq = session.execute(sql_faq, {
            'faq_code' : faq_code
        }).mappings().fetchone()

        # 4. faq가 None인 경우
        if faq is None :
            # session.rollback()
            # result : fail
            # msg : 해당 FAQ가 존재하지 않습니다.
            session.rollback()

            return {
                'result' : 'fail',
                'msg' : '해당 FAQ가 존재하지 않습니다.'
            }

        # 1. 기존 faq['faq_title']과 faq_title 비교
        # 2. 기존 faq['faq_content']와 faq_answer 비교
        # 3. 제목과 답변이 모두 동일한 경우
        if faq['faq_title'] == faq_title and faq['faq_content'] == faq_answer :
            # session.rollback()
            # result : fail
            # msg : 변경된 내용이 없습니다.
            session.rollback()
            return {
                'result' : 'fail',
                'msg' : '변경된 내용이 없습니다.'
            }
    
        sql_update = text('''
            update faq
            set faq_title = :faq_title,
                faq_content = :faq_answer
            where faq_code = :faq_code
        ''')

        session.execute(sql_update, {
            'faq_title' : faq_title,
            'faq_answer' : faq_answer,
            'faq_code' : faq_code
        })

        session.commit()

    # 1. except SQLAlchemyError as e 활용
    except SQLAlchemyError as e:
        # 2. session.rollback()
        session.rollback()
        # 3. 기존 프로젝트 형식에 맞춰 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 4. HTTPException 활용
        # status_code : 503
        # detail : FAQ 수정 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.
        raise HTTPException(
            status_code=503,
            detail='FAQ 수정 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    return {
        'result' : 'success',
        'msg' : 'FAQ 수정이 정상적으로 완료되었습니다.'
    }

@router.get("/admin/travel")
def admin_travel_list(
    request: Request,
    session: Session = Depends(get_session),
    placesPage:int = 1):

    # 1. 기존 query 수신 및 strip() 적용
    query = request.query_params.get('query', '').strip()

    # 2. 기존 status 수신 유지
    status = request.query_params.get('status', '전체')

    # 3. 기존 sort 수신 유지
    sort = request.query_params.get('sort', '최신순')

    # 4. 허용되는 공개 상태 리스트 선언
    # 변수명 : statusTypes
    # 전체, 공개, 비공개
    statusTypes = ['전체', '공개', '비공개']

    # 5. status가 허용되는 값에 없는 경우
        # status = '전체'
    if status not in statusTypes :
        status = '전체'

    # 6. 허용되는 정렬 리스트 선언
    # 변수명 : sortTypes
    # 최신순, 오래된 순
    sortTypes = ['최신순', '오래된 순']

    # 7. sort가 허용되는 값에 없는 경우
        # sort = '최신순'
    if sort not in sortTypes :
        sort = '최신순'

    if status == '공개':
        board_private = 0
    elif status == '비공개':
        board_private = 1
    else:
        board_private = -1

    if sort == '오래된 순':
        board_sort = 'asc'
    else:
        board_sort = 'desc'

    # 1. try문 선언
    try :
        # 2. 기존 sql_places_cnt SQL을 먼저 배치
        # 불필요한 order by 제거
        # f-string도 제거 가능
        sql_places_cnt = text('''
            select count(*) as placesCnt
            from travel_places
            where (place_title like :query
                or place_content like :query)
            and (:board_private = -1 or place_private = :board_private)
        ''')

        # 3. 기존 places_cnt 조회 코드 유지
        # 불필요한 places_page_view 바인딩 제거
        places_cnt = session.execute(sql_places_cnt, {
            'query': f'%{query}%',
            'board_private': board_private
        }).mappings().fetchone()

        # 4. 기존 places_page_cnt 계산 유지
        places_page_cnt = places_cnt['placesCnt']
        places_total_page = int(places_page_cnt / 5)

        # 5. 기존 places_total_page 계산 유지
        # 6. 나머지가 있는 경우 전체 페이지 +1
        if places_page_cnt % 5 != 0:
            places_total_page += 1

        # 7. places_total_page가 0인 경우
            # places_total_page = 1
        if places_total_page == 0 :
            places_total_page = 1

        # 8. placesPage가 1보다 작은 경우
            # placesPage = 1
        if placesPage < 1 :
            placesPage = 1

        # 9. placesPage가 places_total_page보다 큰 경우
            # placesPage = places_total_page
        if placesPage > places_total_page :
            placesPage = places_total_page

        # 10. 기존 places_page_view 계산
        places_page_view = (placesPage * 5) - 5

        sql_places = text(f'''
            select 
                place_code,
                place_title,
                place_region,
                place_private
            from travel_places
            where (place_title like :query
                or place_content like :query)
            and (:board_private = -1 or place_private = :board_private)
            order by place_code {board_sort}
            limit :places_page_view, 5
        ''')

        places = session.execute(sql_places, {
            'query': f'%{query}%',
            'board_private': board_private,
            'places_page_view': places_page_view
        }).mappings().fetchall()
    # 1. except SQLAlchemyError as e 활용
    except SQLAlchemyError as e:
        # 2. 기존 프로젝트 형식에 맞춰 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 3. raise HTTPException 활용
        # status_code : 503
        # detail : 여행지 목록 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.
        raise HTTPException(
            status_code=503,
            detail='여행지 목록 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    return templates.TemplateResponse(request, "pages/admin/travel/list.html",{
        'travel_places' : places,
        'query' : query,
        'status' : status,
        'sort' : sort,
        'places_total_page' : places_total_page,
        'placesPage' : placesPage
    })

@router.get("/admin/travel/detail")
def admin_travel_detail(
    request: Request,
    place_code: int,
    session: Session = Depends(get_session)
    ):

    # 1. place_code가 1보다 작은지 검증
    if place_code < 1 :
        # raise HTTPException 활용
        # status_code : 400
        # detail : 유효하지 않은 여행지 번호입니다.
        raise HTTPException(
            status_code=400,
            detail='유효하지 않은 여행지 번호입니다.'
        )

    # 2. try문 선언
    try :
        # 3. 기존 sql_travel_detail SQL 유지
        sql_travel_detail = text('''
            select 
                place_code,
                place_title,
                place_image,
                place_region,
                place_address,
                place_content_type_id,
                place_private,
                place_content_id
            from travel_places
            where place_code = :place_code
        ''')

        # 4. 기존 travel_detail 조회 코드 유지
        # mappings().fetchone()
        travel_detail = session.execute(sql_travel_detail, {
            'place_code' : place_code
        }).mappings().fetchone()


        # 5. travel_detail이 None인 경우
        if travel_detail is None :
            # raise HTTPException 활용
            # status_code : 404
            # detail : 해당 여행지가 존재하지 않습니다.
            raise HTTPException(
                status_code=404,
                detail='해당 여행지가 존재하지 않습니다.'
            )

    # 6. except SQLAlchemyError as e 활용
    except SQLAlchemyError as e:
        # 7. 기존 프로젝트 형식에 맞춰 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 8. raise HTTPException 활용
        # status_code : 503
        # detail : 여행지 상세 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.
        raise HTTPException(
            status_code=503,
            detail='여행지 상세 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

    # 9. 기존 TemplateResponse 유지
    # try-except 외부에 작성
    return templates.TemplateResponse(request, "pages/admin/travel/detail.html", {
        'travel_detail' : travel_detail
    })

@router.get("/admin/travel/write")
def admin_travel_write(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/travel/write.html")

# 여행지 추가
@router.post('/admin/travel/add')
async def admin_travel_add(
    placeTitle: str = Form(),
    placeRegion: str = Form(),
    placeContentType: int = Form(),
    placePublic: int = Form(),
    placeAddr: str = Form(''),
    placeLongitude: float = Form(None),
    placeLatitude: float = Form(None),
    placeIntro: str = Form(''),
    placeInfo: str = Form(''),
    placeFile: UploadFile = File(None),
    session: Session = Depends(get_session)
):

    # 1. 여행지명 앞뒤 공백 제거
    # placeTitle
    placeTitle = placeTitle.strip()

    # 2. 지역 앞뒤 공백 제거
    # placeRegion
    placeRegion = placeRegion.strip()

    # 3. 주소 앞뒤 공백 제거
    # placeAddr
    placeAddr = placeAddr.strip()

    # 4. 여행지 소개 앞뒤 공백 제거
    # placeIntro
    placeIntro = placeIntro.strip()

    # 5. 여행지 이용정보 앞뒤 공백 제거
    # placeInfo
    placeInfo = placeInfo.strip()

    # 필수 입력값 검증
    if placeTitle == '' :
        return {
            'result' : 'fail',
            'msg' : '여행지명을 입력해주세요.'
        }
    
    if placeRegion == '':
        return {
            'result' : 'fail',
            'msg' : '지역을 입력해주세요.'
        }

    # 1. placeTitle 최대 길이 검증
    if len(placeTitle) > 200 :
        return {
            'result' : 'fail',
            'msg' : '여행지명은 200자 이하로 입력해주세요.'
        }

    # 2. placeRegion 최대 길이 검증
    if len(placeRegion) > 20 :
        return {
            'result' : 'fail',
            'msg' : '지역명은 20자 이하로 입력해주세요.'
        }     

    # 3. placeAddr 최대 길이 검증
    if len(placeAddr) > 255 :
        return {
            'result' : 'fail',
            'msg' : '주소는 255자 이하로 입력해주세요.'
        }     

    # 4. try문 선언
    try :
        # 5. placeTitle UTF-8 인코딩 검증
        placeTitle.encode('utf-8')

        # 6. placeRegion UTF-8 인코딩 검증
        placeRegion.encode('utf-8')

        # 7. placeAddr UTF-8 인코딩 검증
        placeAddr.encode('utf-8')

        # 8. placeIntro UTF-8 인코딩 및 최대 바이트 검증
        if len(placeIntro.encode('utf-8')) > 65535 :
            return {
                'result' : 'fail',
                'msg' : '여행지 소개 내용이 너무 깁니다.'
            }
        
        # 9. placeInfo UTF-8 인코딩 및 최대 바이트 검증
        if len(placeInfo.encode('utf-8')) > 65535 :
                return {
                'result' : 'fail',
                'msg' : '여행지 이용정보 내용이 너무 깁니다.'
            }

    # 10. except UnicodeEncodeError 활용
    except UnicodeEncodeError :
        # result : fail
        # msg : 유효하지 않은 여행지 입력 내용입니다.
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 여행지 입력 내용입니다.'
        }

    # if placeLongitude is None or placeLatitude is None :
    #     return {
    #         'result' : 'fail',
    #         'msg': '경도와 위도는 모두 입력하거나 모두 비워주세요.'
    #     }

    # # 변경 전
    # not (placeLongitude is not None and placeLatitude is not None)

    # or 

    # not (placeLongitude is None and placeLatitude is None)

    # 변경
    if (placeLongitude is None or placeLatitude is None) and (placeLongitude is not None or placeLatitude is not None) :
        return {
            'result' : 'fail',
            'msg': '경도와 위도는 모두 입력하거나 모두 비워주세요.'
        }   

    if placeLongitude == 0 or placeLatitude == 0 :
        return {
            'result' : 'fail',
            'msg': '경도와 위도에는 0을 입력할 수 없습니다.'
        }   
    
    if placeLongitude is not None :
        if not (-180 <= placeLongitude <= 180) :
            return {
                'result' : 'fail',
                'msg' : '경도는 -180 ~ 180 사이의 범위를 입력해주세요.'
            }

    if placeLatitude is not None :
        if not (-90 <= placeLatitude <= 90) :
            return {
                'result' : 'fail',
                'msg' : '위도는 -90 ~ 90 사이의 범위를 입력해주세요.'
            }

    if placePublic not in [0, 1] :
        return {
            'result' : 'fail',
            'msg' : '공개 여부는 공개/비공개 중에서만 선택해주세요.'
        }

    content_types = [12, 14, 15, 28, 32, 38, 39]

    if placeContentType not in content_types :
        return {
            'result' : 'fail',
            'msg' : '올바른 관광 유형을 선택해주세요.'
        }
        
    # 이미지 저장 경로 설정
    BASE_DIR = Path(__file__).resolve().parent.parent

    UPLOAD_DIR = BASE_DIR / 'assets' / 'uploads'

    place_image = None
    TARGET_PATH = None

    # 이미지 첨부 시 파일 저장
    if placeFile != None:

        # suffix로 파일 확장자 가져오기 (.jpeg)
        file_set = ['.jpg', '.png', '.jpeg']
        file_set_check = Path(placeFile.filename).suffix.lower()

        if file_set_check not in file_set :
            return {
                'result' : 'fail',
                'msg' : "'.jpg', '.png', '.jpeg' 만 첨부 가능합니다."
            }

        # 5MB 이상 일 경우 첨부 불가 로직 
        file_size = 5 * 1024 * 1024

        if placeFile.size is None or placeFile.size > file_size or placeFile.size == 0 :
          return {
                'result' : 'fail',
                'msg' : '파일 용량을 확인해주세요. (1Byte ~ 5MB)'
            }

        FILENAME_SAFE = f'{uuid.uuid4().hex}{file_set_check}'

        # 1. 기존 TARGET_PATH 선언 유지
        TARGET_PATH = UPLOAD_DIR / FILENAME_SAFE

        # 2. try문 선언
        try :
            # 3. UPLOAD_DIR.mkdir() 실행
            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

            # 4. 기존 with문을 활용한 이미지 저장 유지
            with TARGET_PATH.open('wb') as buffer:
                shutil.copyfileobj(placeFile.file, buffer)

            # 5. 기존 place_image 경로 설정 유지
            place_image = f'/assets/uploads/{FILENAME_SAFE}'

        except OSError as e :
            # 이미지 저장 실패 로그
            print('[File] 오류가 발생했습니다 : ', type(e).__name__)

            # 불완전하게 저장된 이미지 삭제
            try :
                if TARGET_PATH is not None :
                    TARGET_PATH.unlink(missing_ok=True)

            except OSError as file_error :
                # 이미지 삭제 실패 로그
                print('[File] 오류가 발생했습니다 : ', type(file_error).__name__)

            # 이미지 저장 실패 시 등록 중단
            raise HTTPException(
                status_code=503,
                detail='여행지 이미지 저장 중 오류가 발생했습니다. 다시 시도해주세요.'
            )

    # 여행지 정보 등록
    sql_place_add = text('''
        insert into travel_places (
            place_region,
            place_title,
            place_content,
            place_image,
            place_longitude,
            place_latitude,
            place_info,
            place_content_type_id,
            place_private,
            place_address
        )
        values (
            :place_region,
            :place_title,
            :place_content,
            :place_image,
            :place_longitude,
            :place_latitude,
            :place_info,
            :place_content_type_id,
            :place_private,
            :place_address
        )
    ''')

    commit_started = False
    try:

        result = session.execute(sql_place_add, {
            'place_region' : placeRegion,
            'place_title' : placeTitle,
            'place_content' : placeIntro,
            'place_image' : place_image,
            'place_longitude' : placeLongitude,
            'place_latitude' : placeLatitude,
            'place_info' : placeInfo,
            'place_content_type_id' : placeContentType,
            'place_private' : placePublic,
            'place_address' : placeAddr
        })

        place_code = result.lastrowid
        # print(place_code)
        # print(type(place_code))
        # print(result.rowcount)

        commit_started = True
        session.commit()
        # session.rollback()
    except SQLAlchemyError as e :
        session.rollback()
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 3. commit_started가 False이고
        # TARGET_PATH가 None이 아닌 경우
        if commit_started == False and TARGET_PATH is not None :
            # 4. 별도의 try문 선언
            try :
                # TARGET_PATH.unlink(missing_ok=True)
                TARGET_PATH.unlink(missing_ok=True)
            except OSError as file_error :
            # 5. except OSError as file_error 활용
                # 파일 삭제 실패 로그 출력
                print('[File] 오류가 발생했습니다 : ', type(file_error).__name__)

        raise HTTPException(
            status_code=503,
            detail='여행지 등록 중 데이터베이스 오류가 발생했습니다. 등록 상태를 확인해주세요.'
        )

    
    try :
        response = es_place_index(place_code)

        if response is not None and response['result'] == 'created':
            return {
                'result': 'success',
                'msg': '여행지 등록이 완료되었습니다.'
            }
       
    except (SQLAlchemyError, OpenAIError, ApiError, TransportError) as e :
        print('오류가 발생했습니다 : ', type(e).__name__)

    return {
        'result' : 'partial',
        'msg' : '여행지는 등록되었으나 검색 데이터 동기화에 문제가 발생했습니다.',
        'place_code' : place_code
    }


def es_place_document(place_code: int):
    with Session(engine) as session :
        sql = text('''
            select *
            from travel_places
            where place_code = :place_code
        ''')

        place = session.execute(sql, {
            'place_code' : place_code
        }).mappings().fetchone()

        if place is None :
            return None

        # print('-'*30)
        # print(place)
        # print(type(place))

        # print('-'*30)
        document = dict(place)
        # print('document : ', document)
        # print('document_type : ', type(document))

        longitude = document['place_longitude']
        latitude = document['place_latitude']

        if longitude == None or longitude == 0 :
            document['place_longitude'] = None
        else :
            document['place_longitude'] = float(longitude)

        if latitude == None or latitude == 0 :
            document['place_latitude'] = None
        else :
            document['place_latitude'] = float(latitude)

        if document['place_longitude'] is not None and document['place_latitude'] is not None :
            document['place_location'] = {
                'lon' : document['place_longitude'],
                'lat' : document['place_latitude']
            }
        else :
            document['place_location'] = None

        # print('-'*30)
        # print('최종 document : ', document)
        # print(type(document['place_longitude']))
        # print(type(document['place_latitude']))

        return document

def es_place_embedding(document: dict):

    content_types = {
        12:'관광지', 
        14:'문화시설', 
        15:'축제공연행사', 
        28:'레포츠', 
        32:'숙박', 
        38:'쇼핑', 
        39:'음식점'
    }

    place = document

    type_id = place['place_content_type_id']
    type_name = content_types.get(type_id, '기타')

    content = (
        f"여행지명: {place['place_title'] or ''}\n"
        f"지역: {place['place_region'] or ''}\n"
        f"유형: {type_name}\n"
        f"주소: {place['place_address'] or ''}\n"
        f"소개: {place['place_content'] or ''}\n"
        f"이용정보: {place['place_info'] or ''}\n"
    )

    client = OpenAI(api_key=OPENAI_API_KEY)

    result = client.embeddings.create(
        model='text-embedding-3-small',
        input=content,
        encoding_format='float',
        dimensions=768
    )

    embedding = result.data[0].embedding

    # print('임베딩 요소 자료형 : ', type(embedding[0]))

    return embedding

def es_place_index(place_code: int):
    document = es_place_document(place_code)

    if document is None :
        return None

    embedding = es_place_embedding(document)

    document['embedding'] = embedding

    # print('문서 자료형 : ', type(document))
    # print('문서 필드 목록 : ', document.keys())
    # print('여행지 PK : ', document['place_code'])
    # print('임베딩 차원 : ', len(document['embedding']))
    # print('임베딩 일부 : ', document['embedding'][:5])

    response = es.index(
        index=ES_INDEX,
        id=document['place_code'],
        document=document,
        refresh='wait_for',
        op_type='create'
    )

    return response

def es_place_update(place_code: int):

    document = es_place_document(place_code)

    if document is None :
        return None

    embedding = es_place_embedding(document)

    document['embedding'] = embedding

    response = es.index(
        index=ES_INDEX,
        id=document['place_code'],
        document=document,
        refresh='wait_for'
    )

    return response

def es_place_private_update(place_code: int, place_private: int):

    isElastic = es.exists(
        index=ES_INDEX,
        id=place_code
    )

    if isElastic :
        response = es.update(
            index=ES_INDEX,
            id=place_code,
            doc={
                'place_private': place_private
            },
            refresh='wait_for'
        )

        return response
    else :
        return es_place_update(place_code)


@router.get("/admin/travel/edit")
def admin_travel_edit(
    request: Request,
    place_code: int,
    session: Session = Depends(get_session)):

    # 1. place_code가 1보다 작은지 검증
        # HTTPException
        # status_code : 400
        # detail : 유효하지 않은 여행지 번호입니다.
    if place_code < 1 :
        raise HTTPException(
            status_code=400,
            detail='유효하지 않은 여행지 번호입니다.'
        )

    # 2. try문 선언
    try :
        # 3. 기존 sql_travel SQL 유지
        sql_travel = text('''
            select  
                place_code,
                place_title,
                place_region,
                place_content_type_id,
                place_private,
                place_address,
                place_longitude,
                place_latitude,
                place_content,
                place_info,
                place_image
            from travel_places
            where place_code = :place_code
        ''')

        # 4. 기존 travel 조회 코드 유지
        travel = session.execute(sql_travel,{
            'place_code' : place_code
        }).mappings().fetchone()

        # 5. travel이 None인 경우
            # HTTPException
            # status_code : 404
            # detail : 해당 여행지가 존재하지 않습니다.
        if travel is None :
            raise HTTPException(
                status_code=404,
                detail='해당 여행지가 존재하지 않습니다.'
            )

    # 6. except SQLAlchemyError as e 활용
    except SQLAlchemyError as e:
        # 7. 기존 MariaDB 오류 로그 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 8. HTTPException
        # status_code : 503
        # detail : 여행지 수정 정보 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.
        raise HTTPException(
            status_code=503,
            detail='여행지 수정 정보 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )
    # 9. 기존 TemplateResponse 유지
    # try-except 외부에 작성
    return templates.TemplateResponse(request, "pages/admin/travel/edit.html", {
        'travel' : travel
    })

# 수정완료
@router.post('/admin/travel/edit/done')
async def admin_travel_edit_done(
    placeCode: int = Form(),
    placeTitle: str = Form(),
    placeRegion: str = Form(),
    placeContentType: int = Form(),
    placePublic: int = Form(),
    placeAddr: str = Form(''),
    placeLongitude: float = Form(None),
    placeLatitude: float = Form(None),
    placeIntro: str = Form(''),
    placeInfo: str = Form(''),
    placeFile: UploadFile = File(None),
    imageDelete: int = Form(0),
    session: Session = Depends(get_session)
):

    # 1. placeCode가 1보다 작은지 검증
        # result : fail
        # msg : 유효하지 않은 여행지 번호입니다.
    if placeCode < 1 :
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 여행지 번호입니다.'
        }

    # 1. 여행지명 앞뒤 공백 제거
    # placeTitle
    placeTitle = placeTitle.strip()

    # 2. 지역 앞뒤 공백 제거
    # placeRegion
    placeRegion = placeRegion.strip()

    # 3. 주소 앞뒤 공백 제거
    # placeAddr
    placeAddr = placeAddr.strip()

    # 4. 여행지 소개 앞뒤 공백 제거
    # placeIntro
    placeIntro = placeIntro.strip()

    # 5. 여행지 이용정보 앞뒤 공백 제거
    # placeInfo
    placeInfo = placeInfo.strip()

    # 필수 입력값 검증
    if placeTitle == '' :
        return {
            'result' : 'fail',
            'msg' : '여행지명을 입력해주세요.'
        }
    
    if placeRegion == '':
        return {
            'result' : 'fail',
            'msg' : '지역을 입력해주세요.'
        }

    # 1. placeTitle 최대 길이 검증
    if len(placeTitle) > 200 :
        return {
            'result' : 'fail',
            'msg' : '여행지명은 200자 이하로 입력해주세요.'
        }

    # 2. placeRegion 최대 길이 검증
    if len(placeRegion) > 20 :
        return {
            'result' : 'fail',
            'msg' : '지역명은 20자 이하로 입력해주세요.'
        }     

    # 3. placeAddr 최대 길이 검증
    if len(placeAddr) > 255 :
        return {
            'result' : 'fail',
            'msg' : '주소는 255자 이하로 입력해주세요.'
        }     

    # 4. try문 선언
    try :
        # 5. placeTitle UTF-8 인코딩 검증
        placeTitle.encode('utf-8')

        # 6. placeRegion UTF-8 인코딩 검증
        placeRegion.encode('utf-8')

        # 7. placeAddr UTF-8 인코딩 검증
        placeAddr.encode('utf-8')

        # 8. placeIntro UTF-8 인코딩 및 최대 바이트 검증
        if len(placeIntro.encode('utf-8')) > 65535 :
            return {
                'result' : 'fail',
                'msg' : '여행지 소개 내용이 너무 깁니다.'
            }
        
        # 9. placeInfo UTF-8 인코딩 및 최대 바이트 검증
        if len(placeInfo.encode('utf-8')) > 65535 :
                return {
                'result' : 'fail',
                'msg' : '여행지 이용정보 내용이 너무 깁니다.'
            }

    # 10. except UnicodeEncodeError 활용
    except UnicodeEncodeError :
        # result : fail
        # msg : 유효하지 않은 여행지 입력 내용입니다.
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 여행지 입력 내용입니다.'
        }

    # 변경
    if (placeLongitude is None or placeLatitude is None) and (placeLongitude is not None or placeLatitude is not None) :
        return {
            'result' : 'fail',
            'msg': '경도와 위도는 모두 입력하거나 모두 비워주세요.'
        }   

    if placeLongitude == 0 or placeLatitude == 0 :
        return {
            'result' : 'fail',
            'msg': '경도와 위도에는 0을 입력할 수 없습니다.'
        }   
    
    if placeLongitude is not None :
        if not (-180 <= placeLongitude <= 180) :
            return {
                'result' : 'fail',
                'msg' : '경도는 -180 ~ 180 사이의 범위를 입력해주세요.'
            }

    if placeLatitude is not None :
        if not (-90 <= placeLatitude <= 90) :
            return {
                'result' : 'fail',
                'msg' : '위도는 -90 ~ 90 사이의 범위를 입력해주세요.'
            }

    if placePublic not in [0, 1] :
        return {
            'result' : 'fail',
            'msg' : '공개 여부는 공개/비공개 중에서만 선택해주세요.'
        }

    content_types = [12, 14, 15, 28, 32, 38, 39]

    if placeContentType not in content_types :
        return {
            'result' : 'fail',
            'msg' : '올바른 관광 유형을 선택해주세요.'
        }

    image_delete_code = [0, 1]

    if imageDelete not in image_delete_code :
        return {
            'result' : 'fail',
            'msg' : '잘못된 접근입니다.'
        }

    if placeFile != None:

        file_set = ['.jpg', '.png', '.jpeg']
        file_set_check = Path(placeFile.filename).suffix.lower()

        if file_set_check not in file_set :
            return {
                'result' : 'fail',
                'msg' : "'.jpg', '.png', '.jpeg' 만 첨부 가능합니다."
            }

        file_size = 5 * 1024 * 1024

        if placeFile.size is None or placeFile.size > file_size or placeFile.size == 0 :
            return {
                'result' : 'fail',
                'msg' : '파일 용량을 확인해주세요. (1Byte ~ 5MB)'
            }

    try :
        # 1. 기존 여행지 조회
        sql_travel = text('''
            select place_image
            from travel_places
            where place_code = :place_code
            for update
        ''')

        travel = session.execute(sql_travel, {
            'place_code' : placeCode
        }).mappings().fetchone()

        if travel == None:
            session.rollback()
            return {
                'result' : 'fail',
                'msg' : '존재하지 않는 여행지입니다.'
            }
    except SQLAlchemyError as e :
        session.rollback()
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='기존 여행지 정보를 조회하는 중 데이터베이스 오류가 발생했습니다. 잠시 후 다시 시도해주세요.'
        )

    # 2. 이미지 저장 경로 설정
    BASE_DIR = Path(__file__).resolve().parent.parent

    UPLOAD_DIR = BASE_DIR / 'assets' / 'uploads'

    # 3. 기존 이미지 경로 가져오기
    place_image = travel['place_image']
    TARGET_PATH = None

    # 4. 새로운 이미지가 첨부된 경우
    if placeFile != None:

        FILENAME_SAFE = f'{uuid.uuid4().hex}{file_set_check}'

        TARGET_PATH = UPLOAD_DIR / FILENAME_SAFE

        try :
            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

            with TARGET_PATH.open('wb') as buffer:
                shutil.copyfileobj(placeFile.file, buffer)

            place_image = f'/assets/uploads/{FILENAME_SAFE}'

        except OSError as e :
            session.rollback()

            print('[File] 오류가 발생했습니다 : ', type(e).__name__)

            try :
                if TARGET_PATH is not None :
                    TARGET_PATH.unlink(missing_ok=True)

            except OSError as file_error :
                print('[File] 오류가 발생했습니다 : ', type(file_error).__name__)

            raise HTTPException(
                status_code=503,
                detail='여행지 이미지 저장 중 오류가 발생했습니다. 다시 시도해주세요.'
            )

    elif imageDelete == 1:
        place_image = None


    # 6. 여행지 정보 수정
    commit_started = False
    try :
        sql_place_edit = text('''
            update travel_places
            set
                place_region = :place_region,
                place_title = :place_title,
                place_content = :place_content,
                place_image = :place_image,
                place_longitude = :place_longitude,
                place_latitude = :place_latitude,
                place_info = :place_info,
                place_content_type_id = :place_content_type_id,
                place_private = :place_private,
                place_address = :place_address,
                place_detail_synced = 1
            where place_code = :place_code
        ''')

        session.execute(sql_place_edit, {
            'place_region' : placeRegion,
            'place_title' : placeTitle,
            'place_content' : placeIntro,
            'place_image' : place_image,
            'place_longitude' : placeLongitude,
            'place_latitude' : placeLatitude,
            'place_info' : placeInfo,
            'place_content_type_id' : placeContentType,
            'place_private' : placePublic,
            'place_address' : placeAddr,
            'place_code' : placeCode
        })

        commit_started = True
        session.commit()

    except SQLAlchemyError as e :
        session.rollback()
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        # 3. commit_started가 False이고
        # TARGET_PATH가 None이 아닌 경우
        if commit_started == False and TARGET_PATH is not None :
            # 4. 별도의 try문 선언
            try :
                # TARGET_PATH.unlink(missing_ok=True)
                TARGET_PATH.unlink(missing_ok=True)
            except OSError as file_error :
            # 5. except OSError as file_error 활용
                # 파일 삭제 실패 로그 출력
                print('[File] 오류가 발생했습니다 : ', type(file_error).__name__)

        raise HTTPException(
            status_code=503,
            detail='여행지 수정 중 데이터베이스 오류가 발생했습니다. 수정 상태를 확인해주세요.'
        )  
     
    success_codes = ['updated', 'created']

    try :
        response = es_place_update(placeCode)    

        if response is not None and response['result'] in success_codes :
            return {
                'result' : 'success',
                'msg' : '여행지 수정이 완료되었습니다.'
            }

    except (SQLAlchemyError, OpenAIError, ApiError, TransportError) as e:
        print('오류가 발생했습니다 : ', type(e).__name__)

    return {
        'result' : 'partial',
        'msg' : '여행지는 수정되었으나 검색 데이터 동기화에 문제가 발생했습니다.',
        'place_code' : placeCode
    }

@router.post('/admin/travel/edit/private')
async def admin_travel_edit_private(
    request:Request,
    session: Session = Depends(get_session)
):

    # 1. try문을 활용하여 JSON 요청 데이터 수신
    try :
        data = await request.json()
    # 2. except ValueError 활용
        # result : fail
        # msg : 잘못된 요청 데이터입니다.
    except ValueError :
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    # 3. isinstance()를 활용하여 dict 타입 검증
        # result : fail
        # msg : 잘못된 요청 데이터입니다.
    if not isinstance(data, dict) :
        return {
            'result' : 'fail',
            'msg' : '잘못된 요청 데이터입니다.'
        }

    # 1. placeCode 수신
    # 변수명 : place_code
    place_code = data.get('placeCode', '')

    # 2. str 타입인지 검증
    # isinstance(), isascii(), isdigit() 활용
    if not isinstance(place_code, str) or not place_code.isascii() or not place_code.isdigit() :
        return {
            'result' : 'fail',
            'msg' : '잘못된 여행지 코드입니다.'
        }

    # 3. try문을 활용하여 int 타입으로 변환
    try :
        place_code = int(place_code)
    # 4. except ValueError 처리
    except ValueError :
        return {
            'result' : 'fail',
            'msg' : '잘못된 여행지 코드입니다.'
        }

    # 5. place_code가 1보다 작은지 검증
    if place_code < 1 :
        # 모든 실패 응답
        # result : fail
        # msg : 잘못된 여행지 코드입니다.
        return {
            'result' : 'fail',
            'msg' : '잘못된 여행지 코드입니다.'
        }

    try :
        sql_edit = text('''
            select place_private 
            from travel_places
            where place_code = :place_code
            for update
        ''')

        edit = session.execute(sql_edit, {
            'place_code' : place_code
        }).mappings().fetchone()

        if edit == None :
            session.rollback()
            return {
                'result' : 'fail',
                'msg' : '존재하지 않는 여행지입니다.'
            }
        
        # 5. edit['place_private']가 0 또는 1인지 검증
        # not in [0, 1] 활용
        privateTypes = [0, 1]

        if edit['place_private'] not in privateTypes :
            # session.rollback()
            # result : fail
            # msg : 변경할 수 없는 여행지 공개 상태입니다.
            session.rollback()
            return {
                'result' : 'fail',
                'msg' : '변경할 수 없는 여행지 공개 상태입니다.'
            }

        # 6. 기존 공개 상태 변환 코드 유지
        # 0 → 1
        # 1 → 0
        if edit['place_private'] == 0 :
            place_private = 1
        else :
            place_private = 0
        
        sql_private_update = text('''
            update travel_places
            set place_private = :place_private
            where place_code = :place_code
        ''')

        session.execute(sql_private_update, {
            'place_code' : place_code,
            'place_private' : place_private
        })

        session.commit()
    except SQLAlchemyError as e :
        session.rollback()
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='여행지 공개 여부 변경 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )           

    try :
        success_codes = ['updated', 'noop', 'created']

        response = es_place_private_update(place_code, place_private)

        if response is not None and response['result'] in success_codes :
            if place_private == 1 :
                return {
                    'result' : 'success',
                    'msg' : '비공개로 변경이 완료되었습니다.'
                    }
            else :
                return {
                    'result' : 'success',
                    'msg' : '공개로 변경이 완료되었습니다.'
                }

    except (SQLAlchemyError, OpenAIError, ApiError, TransportError) as e :
        print('[Elasticsearch] 오류가 발생했습니다 : ', type(e).__name__)

    return {
        'result' : 'partial',
        'msg' : '공개 여부는 변경되었으나 검색 데이터 동기화에 문제가 발생했습니다.',
        'place_code' : place_code,
        'place_private' : place_private
    }

@router.get("/admin/llm")
def admin_llm_list(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/llm/list.html")

@router.get("/admin/llm/detail")
def admin_llm_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/llm/detail.html")

if __name__ == '__main__':
    # exists = es.exists(
    #     index=ES_INDEX,
    #     id=48826
    # )

    # print(exists)

    # if exists == True :
    #     response = es.delete(
    #         index=ES_INDEX,
    #         id=48826,
    #         refresh='wait_for'
    #     )

    #     print(response)
    # response = es_place_update(1)
    # response = es_place_update(101)
    # response = es_place_update(-1)
    # print(response)

    # response = es_place_update(48831)

    # print(response)

    pass