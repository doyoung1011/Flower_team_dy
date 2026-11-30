"""admin 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request, Depends, Form, UploadFile, File
from fastapi.templating import Jinja2Templates

from config import DATABASE_URL
from sqlalchemy import URL, text
from sqlmodel import create_engine, Session

from datetime import date, timedelta, datetime
from dateutil.relativedelta import relativedelta

import shutil
import uuid

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

engine = create_engine(DATABASE_URL, echo=True)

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

    if ticketsPage < 1:
        ticketsPage = 1
    if postsPage < 1:
        postsPage = 1
    if reportsPage < 1:
        reportsPage = 1

    tickets_page_view = (ticketsPage * 5) - 5
    posts_page_view = (postsPage * 5) - 5
    reports_page_view = (reportsPage * 5) - 5

    sql_users_cnt = text('''
        select count(*) as usersCnt
        from users
    ''')
    users_cnt = session.execute(sql_users_cnt).mappings().fetchone()
    # print(users)

    today = date.today()
    oneMonth = today - relativedelta(months=1) 

    sql_posts_all = text('''
        select count(*) as postsAllCnt
        from board_posts
    ''')
    posts_all_cnt = session.execute(sql_posts_all).mappings().fetchone()

    sql_posts_cnt = text('''
        select count(*) as postsCnt
        from board_posts as bp
        where board_created_at >= :oneMonth
        order by bp.board_created_at desc
    ''')
    posts_cnt = session.execute(sql_posts_cnt,{
        'oneMonth': oneMonth
    }).mappings().fetchone()

    posts_page_count = posts_cnt['postsCnt']
    posts_total_page = int(posts_page_count / 5)

    if posts_page_count % 5 != 0:
        posts_total_page += 1

    sql_posts = text('''
        select * from board_posts as bp
        join users as u 
        on (u.user_code = bp.user_code)
        where board_created_at >= :oneMonth
        order by bp.board_created_at desc
        limit :posts_page_view, 5
    ''')
    posts = session.execute(sql_posts, {
        'oneMonth': oneMonth,
        'posts_page_view' : posts_page_view
    }).mappings().fetchall()
    print(posts)

    sql_places_cnt = text('''
        select count(*) as placesCnt
        from travel_places
    ''')
    places_cnt = session.execute(sql_places_cnt).mappings().fetchone()

    sql_tickets_pending_cnt = text('''
        select count(*) as pendingCnt
        from support_tickets
        where support_status = "PENDING"
    ''')
    tickets_cnt = session.execute(sql_tickets_pending_cnt).mappings().fetchone()

    sql_tickets_pending = text('''
        select * from support_tickets
        where support_status = "PENDING"
        order by support_created_at desc
        limit :tickets_page_view, 5
    ''')
    tickets_pending = session.execute(sql_tickets_pending, {
        'tickets_page_view' : tickets_page_view
    }).mappings().fetchall()

    tickets_page_count = tickets_cnt['pendingCnt']
    tickets_total_page = int(tickets_page_count / 5)

    if tickets_page_count % 5 != 0:
        tickets_total_page += 1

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

    sql_reports = text('''
        select * from board_reports as br
        join board_posts as bp
        on (br.board_code = bp.board_code)
        where br.board_report_created_at >= :oneMonth
        order by br.board_report_created_at desc
        limit :reports_page_view, 5
    ''')
    reports = session.execute(sql_reports,{
        'reports_page_view' : reports_page_view,
        'oneMonth' : oneMonth
    }).mappings().fetchall()

    if reports_page_count % 5 != 0:
        reports_total_page += 1

    return templates.TemplateResponse(request, "pages/admin/dashboard/index.html",{
        'usersCnt' : users_cnt['usersCnt'],
        'postsCnt' : posts_cnt['postsCnt'],
        'placesCnt' : places_cnt['placesCnt'],
        'pendingCnt' : tickets_cnt['pendingCnt'],
        'ticketsPending' : tickets_pending,
        'tickets_page_view' : tickets_page_view,
        'tickets_total_page': tickets_total_page,
        'ticketsPage': ticketsPage,
        'posts_page_view' : posts_page_view,
        'posts_total_page': posts_total_page,
        'postsPage': postsPage,
        'posts' : posts,
        'reports_page_view' : reports_page_view,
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

    # print(request.query_params.get('query', ''))
    # print(request.query_params.get('status', '전체'))
    # print(request.query_params.get('sort', '최신순'))

    query = request.query_params.get('query', '')
    status = request.query_params.get('status', '전체')
    sort = request.query_params.get('sort', '최신순')

    print(query)

    if ticketsPage < 1:
        ticketsPage = 1

    tickets_page_view = (ticketsPage * 5) - 5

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

    sql_tickets = text(f'''
        select * 
        from support_tickets as st
        join users as u
        on st.user_code = u.user_code
        where (st.support_title like :query or st.support_content like :query)
        and (:support_status = 'ALL' or st.support_status = :support_status)
        order by st.support_created_at {support_sort}
        limit :tickets_page_view, 5
    ''')

    tickets = session.execute(sql_tickets, {
        'tickets_page_view' : tickets_page_view,
        'query' : f'%{query}%',
        'support_status' : support_status
    }).mappings().fetchall()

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

    tickets_page_count = tickets_cnt['pendingCnt']
    tickets_total_page = int(tickets_page_count / 5)

    if tickets_page_count % 5 != 0:
        tickets_total_page += 1

    return templates.TemplateResponse(request, "pages/admin/support/list.html", {
        'tickets' : tickets,
        'tickets_page_view' : tickets_page_view,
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

    # print("support_code : ", support_code)

    sql_support_detail = text('''
        select * from support_tickets as st
        join users as u
        on st.user_code = u.user_code
        where support_code = :support_code
    ''')

    support_detail = session.execute(sql_support_detail, {
        'support_code' : support_code
    }).mappings().fetchone()

    # print(support_detail)

    return templates.TemplateResponse(request, "pages/admin/support/detail.html", {
        'support_detail' : support_detail
    })

@router.post("/admin/support/answered")
async def admin_support_answered(
    request: Request,
    session: Session = Depends(get_session)):

    data = await request.json()

    answer = data.get('answer')
    supportCode = data.get('supportCode')
    print(answer)
    print(supportCode)

    today = datetime.now()

    sql_answer = text('''
        update support_tickets
        set 
            support_answered_at = :today, 
            support_answer = :answer,
            support_status = 'ANSWERED'
        where support_code = :supportCode
    ''')

    support_answer = session.execute(sql_answer, {
        'today' : today,
        'answer' : answer,
        'supportCode' : supportCode
    })

    session.commit()

    return {
        'result' : 'success'
    }

# @router.get('/admin/test/answer')
# def test_answer(request: Request):
#     return templates.TemplateResponse(request=request, name="pages/admin/support/answered.html")

@router.get("/admin/members")
def admin_members_list(
    request: Request,
    session: Session = Depends(get_session),
    membersPage: int = 1):

    query = request.query_params.get('query', '')
    status = request.query_params.get('status', '전체')
    sort = request.query_params.get('sort', '오름차순')

    print(query)

    if membersPage < 1:
        membersPage = 1

    members_page_view = (membersPage * 5) - 5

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

    # 회원 목록 조회
    sql_users = text(f'''
        select *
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

    member_page_count = users_cnt['usersCnt']
    members_total_page = int(member_page_count / 5)

    if member_page_count % 5 != 0:
        members_total_page += 1

    return templates.TemplateResponse(request, "pages/admin/members/list.html", {
        'users' : users,
        'members_page_view' : members_page_view,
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

    print('user_code : ', user_code)

    sql_member_detail = text('''
        select * from users
        where user_code = :user_code
    ''')

    member_detail = session.execute(sql_member_detail, {
        'user_code' : user_code
    }).mappings().fetchone()

    # print(member_detail)
    # print(member_detail['user_email'])
    if member_detail['user_email'] != '' :
        email = member_detail['user_email']

        email_id = email.split('@')[0]
        email_domain = email.split('@')[1]
        # print(email_id[3:])
        # print(len(email_id[3:]))
        # print(email_domain)

        id_masking = ''
        for i in range(len(email_id[3:])) :
            id_masking += '*'

        # print(id_masking)

        id_result = f'{email_id[:3]}{id_masking}@{email_domain}'
        # print(id_result)

    if member_detail['user_phone'] != '' :
        phone = member_detail['user_phone']
        phone_1 = phone.split('-')[0]
        phone_2 = phone.split('-')[1]
        phone_3 = phone.split('-')[2]

        print(phone_1, phone_2, phone_3)

        phone_masking = ''
        for i in range(len(phone_2)) :
            phone_masking += '*'

        phone_result = f'{phone_1}-{phone_masking}-{phone_3}'

    sql_report_histoy = text('''
        select * from user_status_history
        where user_code = :user_code
        order by history_created_at desc
    ''')

    report_history = session.execute(sql_report_histoy, {
        'user_code' : user_code
    }).mappings().fetchall()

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
    data = await request.json()

    user_code = data.get('userCode')
    reason = data.get('restrictionReason', '')
    today = datetime.now()

    sql_user_before = text('''
        select * from users
        where user_code = :user_code
        for update
    ''')

    user = session.execute(sql_user_before, {
        'user_code' : user_code
    }).mappings().fetchone()

    if user is None:
        return {
            'result' : 'fail',
            'message' : '존재하지 않는 회원입니다.'
        }

    user_before = user['user_status']

    if data.get('userState') == '정상':
        user_after = 'ACTIVE'
    elif data.get('userState') == '이용 제한':
        user_after = 'SUSPENDED'
    else:
        return {
            'result' : 'fail',
            'message' : '잘못된 회원 상태입니다.'
        }

    if user_before == user_after:
        return {
            'result' : 'fail',
            'message' : '현재 회원 상태와 동일합니다.'
        }

    if reason == None or reason.strip() == '':
        return {
            'result' : 'fail',
            'message' : '상태 변경 사유를 입력해 주세요.'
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

    return {
        'result' : 'success'
    }

@router.get("/admin/boards")
def admin_boards_list(
    request: Request,
    tab: str = 'posts',
    session: Session = Depends(get_session),
    postsPage: int = 1,
    reportsPage: int = 1
):

    query = request.query_params.get('query', '')
    boardType = request.query_params.get('boardType', '전체')
    status = request.query_params.get('status', '전체')
    sort = request.query_params.get('sort', '최신순')

    if tab == 'posts':

        if postsPage < 1:
            postsPage = 1

        posts_page_view = (postsPage * 5) - 5

        if boardType == '자유게시판':
            board_type = 'FREE'
        elif boardType == '여행 후기':
            board_type = 'REVIEW'
        elif boardType == '계획 공유':
            board_type = 'PLAN'
        else:
            board_type = 'ALL'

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

        sql_posts = text(f'''
            select *
            from board_posts as bp
            join users as u
            on bp.user_code = u.user_code
            where bp.board_title like :query
            and (:board_type = 'ALL' or bp.board_type = :board_type)
            and (:board_private = -1 or bp.board_private = :board_private)
            order by bp.board_created_at {board_sort}
            limit :posts_page_view, 5
        ''')

        posts = session.execute(sql_posts, {
            'query': f'%{query}%',
            'board_type': board_type,
            'board_private': board_private,
            'posts_page_view': posts_page_view,
        }).mappings().fetchall()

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

        posts_page_count = posts_cnt['postsCnt']
        posts_total_page = int(posts_page_count / 5)

        if posts_page_count % 5 != 0:
            posts_total_page += 1

        return templates.TemplateResponse(
            request, "pages/admin/boards/list.html", {
                'posts': posts,
                'postsPage': postsPage,
                'posts_page_view': posts_page_view,
                'posts_total_page': posts_total_page,
                'query': query,
                'boardType': boardType,
                'status': status,
                'sort': sort
            }
        )

    else:

        if reportsPage < 1:
            reportsPage = 1

        reports_page_view = (reportsPage * 5) - 5

        if boardType == '자유게시판':
            board_type = 'FREE'
        elif boardType == '여행 후기':
            board_type = 'REVIEW'
        elif boardType == '계획 공유':
            board_type = 'PLAN'
        else:
            board_type = 'ALL'

        if status == '처리 전':
            report_status = 0
        elif status == '처리 완료':
            report_status = 1
        else:
            report_status = -1

        if sort == '오래된 순':
            report_sort = 'asc'
        else:
            report_sort = 'desc'

        sql_reports = text(f'''
            select br.*, bp.board_title, bp.board_type, u.user_nickname
            from board_reports as br
            join board_posts as bp
            on br.board_code = bp.board_code
            join users as u
            on br.user_code = u.user_code
            where (bp.board_title like :query
                or br.report_reason like :query)
            and (:board_type = 'ALL' or bp.board_type = :board_type)
            and (:report_status = -1 or br.board_report_status = :report_status)
            order by br.board_report_created_at {report_sort}
            limit :reports_page_view, 5
        ''')

        reports = session.execute(sql_reports, {
            'query': f'%{query}%',
            'board_type': board_type,
            'report_status': report_status,
            'reports_page_view': reports_page_view
        }).mappings().fetchall()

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

        reports_page_count = reports_cnt['reportsCnt']
        reports_total_page = int(reports_page_count / 5)

        if reports_page_count % 5 != 0:
            reports_total_page += 1

        return templates.TemplateResponse(
            request, "pages/admin/boards/list.html", {
                'reports': reports,
                'reportsPage': reportsPage,
                'reports_page_view': reports_page_view,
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
    data = await request.json()

    boardCodes = data.get('boardCodes', [])

    if len(boardCodes) == 0:
        return {
            'result': 'fail',
            'message': '선택된 게시글이 없습니다.'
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

    return {'result': 'success'}

@router.post('/admin/boards/posts/unhide')
async def admin_boards_posts_update(
    request: Request,
    session: Session = Depends(get_session)
):
    data = await request.json()

    boardCodes = data.get('boardCodes', [])

    if len(boardCodes) == 0:
        return {
            'result': 'fail',
            'message': '선택된 게시글이 없습니다.'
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

    return {'result': 'success'}
    
@router.post('/admin/boards/posts/delete')
async def admin_boards_posts_update(
    request: Request,
    session: Session = Depends(get_session)
):
    data = await request.json()

    boardCodes = data.get('boardCodes', [])

    if len(boardCodes) == 0:
        return {
            'result': 'fail',
            'message': '선택된 게시글이 없습니다.'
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

    return {'result': 'success'}

@router.get('/admin/boards/detail')
def admin_boards_detail(
    request:Request,
    board_code: int,
    session: Session = Depends(get_session)
):
    print("board_code : ", board_code)

    sql_detail = text('''
        select * from board_posts as bp
        join board_reports as br
        on bp.board_code = br.board_code
        join users as u
        on bp.user_code = u.user_code
        where bp.board_code = :board_code
    ''')

    report_detail  = session.execute(sql_detail,{
        'board_code' : board_code
    }).mappings().fetchone()

    sql_reports = text('''
        select * from board_reports
        where board_code = :board_code
    ''')

    reports = session.execute(sql_reports,{
        'board_code' : board_code
    }).mappings().fetchall()

    return templates.TemplateResponse(request, "pages/admin/boards/detail.html", {
        'report_detail' : report_detail,
        'reports' : reports
    })

@router.post('/admin/reports/status')
async def admin_board_reports_status(
    request:Request,
    session: Session = Depends(get_session)
):
    data = await request.json()
    print(data)

    report_code = data.get('reportCode')

    sql_report_update = text('''
        update board_reports
        set board_report_status = 0
        where report_code = :report_code
    ''')

    session.execute(sql_report_update,{
        'report_code' : report_code
    })

    session.commit()

    return {
        'result' : 'success'
    }

@router.post('/admin/reports/after')
async def admin_board_reports_status(
    request:Request,
    session: Session = Depends(get_session)
):
    data = await request.json()
    print(data)

    report_code = data.get('reportCode')

    sql_report_update = text('''
        update board_reports
        set board_report_status = 1
        where report_code = :report_code
    ''')

    session.execute(sql_report_update,{
        'report_code' : report_code
    })

    session.commit()

    return {
        'result' : 'success'
    }

@router.get("/admin/faq")
def admin_faq_list(
    request: Request,
    session: Session = Depends(get_session),
    faqsPage: int = 1):

    query = request.query_params.get('query', '')
    sort = request.query_params.get('sort', '최신순')

    # print(query)
    # print(sort)

    if sort == '오래된 순':
        faq_sort = 'asc'
    else:
        faq_sort = 'desc'

    if faqsPage < 1:
        faqsPage = 1

    faqs_page_view = (faqsPage * 5) - 5

    sql_faqs = text(f'''
        select * 
        from faq
        where (faq_title like :query or faq_content like :query)
        order by faq_code {faq_sort}
        limit :faqs_page_view, 5
    ''')

    faqs = session.execute(sql_faqs, {
        'faqs_page_view' : faqs_page_view,
        'query' : f'%{query}%'
    }).mappings().fetchall()

    sql_faqs_cnt = text(f'''
        select count(*) as faqsCnt 
        from faq
        where (faq_title like :query or faq_content like :query)
        order by faq_code {faq_sort}
    ''')

    faqs_cnt = session.execute(sql_faqs_cnt,{
        'query' : f'%{query}%'
    }).mappings().fetchone()

    faqs_page_count = faqs_cnt['faqsCnt']
    faqs_total_page = int(faqs_page_count / 5)

    if faqs_page_count % 5 != 0:
        faqs_total_page += 1

    return templates.TemplateResponse(request, "pages/admin/faq/list.html", {
        'faqs' : faqs,
        'faqsPage' : faqsPage,
        'faqs_total_page' : faqs_total_page,
        'query' : query,
        'sort' : sort
    })

@router.get("/admin/faq/detail")
def admin_faq_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/detail.html")

@router.get("/admin/faq/write")
def admin_faq_write(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/faq/write.html")

@router.post('/admin/faq/write/insert')
async def admin_faq_write_insert(
    request: Request,
    session: Session = Depends(get_session)
):

    data = await request.json()

    faq_title = data.get('faqTitle', '')
    faq_answer = data.get('faqAnswer', '')

    print(data)
    
    sql_write_insert = text('''
        insert into faq
        (faq_title, faq_content)
        values 
        (:faq_title, :faq_answer)
    ''')

    session.execute(sql_write_insert, {
        'faq_title' : faq_title,
        'faq_answer' : faq_answer
    }) 

    session.commit()

    return {
        'result' : 'success'
    }

@router.post('/admin/faq/delete')
async def admin_faq_delete(
    request:Request,
    session: Session = Depends(get_session)
):
    data = await request.json()

    faq_code = data.get('faqCode', '')

    sql_delete = text('''
        delete from faq
        where faq_code = :faq_code
    ''')

    session.execute(sql_delete,{
        'faq_code' : faq_code
    })

    session.commit()

    return {
        'result' : 'success'
    }

@router.get("/admin/faq/edit")
def admin_faq_edit(
    request: Request,
    faq_code:int,
    session: Session = Depends(get_session)
    ):

    print('faq_code : ', faq_code)

    sql_faqs = text('''
        select * from faq
        where faq_code = :faq_code
    ''')

    faq = session.execute(sql_faqs, {
        'faq_code' : faq_code
    }).mappings().fetchone()

    return templates.TemplateResponse(request, "pages/admin/faq/edit.html", {
        'faq' : faq
    })

@router.post('/admin/faq/edit/done')
async def admin_faq_edit_done(
    request: Request,
    session: Session = Depends(get_session)
):
    data = await request.json()

    faq_code = data.get('faqCode', '')
    faq_title = data.get('faqTitle', '')
    faq_answer = data.get('faqAnswer', '')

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

    return {
        'result' : 'success'
    }

@router.get("/admin/travel")
def admin_travel_list(
    request: Request,
    session: Session = Depends(get_session),
    placesPage:int = 1):

    query = request.query_params.get('query', '')
    status = request.query_params.get('status', '전체')
    sort = request.query_params.get('sort', '최신순')

    if placesPage < 1:
        placesPage = 1

    places_page_view = (placesPage * 5) - 5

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

    sql_places = text(f'''
        select * from travel_places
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

    sql_places_cnt = text(f'''
        select count(*) as placesCnt
        from travel_places
        where (place_title like :query
            or place_content like :query)
        and (:board_private = -1 or place_private = :board_private)
        order by place_code {board_sort}
    ''')

    places_cnt = session.execute(sql_places_cnt, {
        'query': f'%{query}%',
        'board_private': board_private,
        'places_page_view': places_page_view
    }).mappings().fetchone()

    places_page_cnt = places_cnt['placesCnt']
    places_total_page = int(places_page_cnt / 5)

    if places_page_cnt % 5 != 0:
        places_total_page += 1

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

    print('place_code: int : ', place_code)

    sql_travel_detail = text('''
        select * 
        from travel_places
        where place_code = :place_code
    ''')

    travel_detail = session.execute(sql_travel_detail, {
        'place_code' : place_code
    }).mappings().fetchone()

    return templates.TemplateResponse(request, "pages/admin/travel/detail.html", {
        'travel_detail' : travel_detail
    })

@router.get("/admin/travel/write")
def admin_travel_write(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/travel/write.html")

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

    # 필수 입력값 검증
    if placeTitle.strip() == '' or placeRegion.strip() == '':
        return {
            'result' : 'fail',
            'msg' : '여행지명과 지역을 입력해주세요.'
        }

    # 이미지 저장 경로 설정
    BASE_DIR = Path(__file__).resolve().parent.parent

    UPLOAD_DIR = BASE_DIR / 'assets' / 'uploads'
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    place_image = None

    # 이미지 첨부 시 파일 저장
    if placeFile != None:

        FILENAME_ORIG = Path(placeFile.filename).name
        FILENAME_SAFE = f'{uuid.uuid4().hex}_{FILENAME_ORIG}'

        TARGET_PATH = UPLOAD_DIR / FILENAME_SAFE

        with TARGET_PATH.open('wb') as buffer:
            shutil.copyfileobj(placeFile.file, buffer)

        place_image = f'/assets/uploads/{FILENAME_SAFE}'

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

    session.execute(sql_place_add, {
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

    session.commit()

    return {
        'result' : 'success',
        'msg' : '여행지 등록이 완료되었습니다.'
    }

@router.get("/admin/travel/edit")
def admin_travel_edit(
    request: Request,
    place_code: int,
    session: Session = Depends(get_session)):

    print(place_code)

    sql_travel = text('''
        select * from travel_places
        where place_code = :place_code
    ''')

    travel = session.execute(sql_travel,{
        'place_code' : place_code
    }).mappings().fetchone()

    return templates.TemplateResponse(request, "pages/admin/travel/edit.html", {
        'travel' : travel
    })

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

    # 1. 기존 여행지 조회
    sql_travel = text('''
        select *
        from travel_places
        where place_code = :place_code
    ''')

    travel = session.execute(sql_travel, {
        'place_code' : placeCode
    }).mappings().fetchone()

    if travel == None:
        return {
            'result' : 'fail',
            'msg' : '존재하지 않는 여행지입니다.'
        }

    # 필수 입력값 확인
    if placeTitle.strip() == '' or placeRegion.strip() == '':
        return {
            'result' : 'fail',
            'msg' : '여행지명과 지역을 입력해주세요.'
        }

    # 2. 이미지 저장 경로 설정
    BASE_DIR = Path(__file__).resolve().parent.parent

    UPLOAD_DIR = BASE_DIR / 'assets' / 'uploads'
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    # 3. 기존 이미지 경로 가져오기
    place_image = travel['place_image']

    # 4. 새로운 이미지가 첨부된 경우
    if placeFile != None:

        FILENAME_ORIG = Path(placeFile.filename).name
        FILENAME_SAFE = f'{uuid.uuid4().hex}_{FILENAME_ORIG}'

        TARGET_PATH = UPLOAD_DIR / FILENAME_SAFE

        with TARGET_PATH.open('wb') as buffer:
            shutil.copyfileobj(placeFile.file, buffer)

        place_image = f'/assets/uploads/{FILENAME_SAFE}'

    # 5. 기존 이미지 삭제 버튼을 누른 경우
    elif imageDelete == 1:

        place_image = None

    # 6. 여행지 정보 수정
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
            place_address = :place_address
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

    session.commit()

    return {
        'result' : 'success',
        'msg' : '여행지 수정이 완료되었습니다.'
    }

@router.post('/admin/travel/edit/private')
async def admin_travel_edit_private(
    request:Request,
    session: Session = Depends(get_session)
):
    data = await request.json()

    place_code = data.get('placeCode', '')

    sql_edit = text('''
        select * from travel_places
        where place_code = :place_code
    ''')

    edit = session.execute(sql_edit, {
        'place_code' : place_code
    }).mappings().fetchone()

    if edit['place_private'] == 0 :
        sql_private_update = text('''
            update travel_places
            set place_private = 1
            where place_code = :place_code
        ''')

        session.execute(sql_private_update, {
            'place_code' : place_code
        })

        session.commit()

        return {
            'result' : 'success',
            'msg' : '비공개로 변경이 완료되었습니다.'
        }
    else :
        sql_private_update = text('''
            update travel_places
            set place_private = 0
            where place_code = :place_code
        ''')

        session.execute(sql_private_update, {
            'place_code' : place_code
        })

        session.commit()

        return {
            'result' : 'success',
            'msg' : '공개로 변경이 완료되었습니다.'
        }

@router.get("/admin/llm")
def admin_llm_list(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/llm/list.html")

@router.get("/admin/llm/detail")
def admin_llm_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/llm/detail.html")

@router.get("/admin/support/pending-review")
def admin_support_pending_review(request: Request):
    return templates.TemplateResponse(request=request, name="pages/admin/support/pending_review.html")

