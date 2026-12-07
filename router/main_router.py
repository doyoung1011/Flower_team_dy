"""메인페이지 화면 반환 및 데이터 조회 처리."""
from pathlib import Path
from fastapi import APIRouter, Request, HTTPException
from fastapi.templating import Jinja2Templates

from sqlalchemy import text
from sqlmodel import create_engine, Session

from config import DATABASE_URL

from sqlalchemy.exc import SQLAlchemyError

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

engine = create_engine(DATABASE_URL, echo=False)

# 메인페이지 인기 여행지 조회
def get_popular_places():

    # 1. 인기 여행지 조회 SQL 작성
    # - 방금 DBeaver에서 검증한 SQL 사용
    sql = text('''
        select 
            tp.place_code,
            tp.place_title,
            tp.place_region,
            tp.place_address,
            tp.place_image,
            tp.place_content,
            ifnull(tb.bookmark_cnt, 0) as bookmark_cnt
        from travel_places as tp
        left join (
            select
                place_code,
                count(*) as bookmark_cnt
            from travel_bookmarks
            group by place_code
        ) as tb
        on tp.place_code = tb.place_code
        where tp.place_private = 0
        order by bookmark_cnt desc, tp.place_code asc
        limit 6
    ''')

    try:
        # 2. MariaDB Session 연결
        with Session(engine) as session :
            # 3. SQL 실행
            response = session.execute(sql).mappings().fetchall()

            # 4. 조회 결과를 딕셔너리 리스트로 변환
            result = []

            # response의 각 데이터를 딕셔너리로 변환하여 저장
            for item in response :
                result.append(dict(item))

            # 5. 인기 여행지 조회 결과 반환
            return result

    except SQLAlchemyError as e:
        # 6. 데이터베이스 오류 처리
        # - HTTP 상태코드 503
        # - 인기 여행지 조회 관련 오류 메시지
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='인기 여행지 조회에 일시적인 오류가 발생했습니다. 잠시 후 다시 시도해주세요.'
        )

# 메인페이지 인기 여행 후기 조회
def get_popular_reviews():
    # 1. 인기 여행 후기 조회 SQL 작성
    # - DBeaver에서 최종 검증한 SQL 사용
    # - text() 활용
    sql = text('''
        select
            r.board_code,
            r.board_title,
            r.board_content,
            r.board_view_count,
            r.board_up_count,
            r.board_down_count,
            r.board_created_at,
            r.user_nickname,
            -- 첨부 이미지 우선, 없으면 여행지 이미지 사용
            coalesce(r.board_image, r.place_image) as review_image,
            -- 대표 이미지 출처 구분
            case
                when r.board_image is not null then 'BOARD'
                when r.place_image is not null then 'PLACE'
                else 'NONE'
            end as image_type
        from (
            select
                bp.board_code,
                bp.board_title,
                bp.board_content,
                bp.board_view_count,
                bp.board_up_count,
                bp.board_down_count,
                bp.board_created_at,
                u.user_nickname,
                -- 게시글의 첫 번째 첨부 이미지 조회
                (
                    select bf.board_file
                    from board_files as bf
                    where bf.board_code = bp.board_code
                        and lower(bf.board_file) regexp '[.](jpg|jpeg|png|gif|webp)$'
                    order by bf.board_file_code asc
                    limit 1
                ) as board_image,
                -- 연결된 여행계획의 첫 번째 유효한 여행지 이미지 조회
                (
                    select tp.place_image
                    from travel_schedules as ts
                    join travel_places as tp
                        on ts.place_code = tp.place_code
                    where ts.plan_code = bp.plan_code
                        and tp.place_private = 0
                        and tp.place_image is not null
                        and trim(tp.place_image) != ''
                    order by
                        ts.schedule_day asc,
                        ts.schedule_order asc
                    limit 1
                ) as place_image
            from board_posts as bp
            join users as u
                on bp.user_code = u.user_code
            where bp.board_type = 'REVIEW'
                and bp.board_private = 0
            order by
                bp.board_view_count desc,
                bp.board_up_count desc,
                bp.board_created_at desc,
                bp.board_code desc
            limit 3
        ) as r
        order by
            r.board_view_count desc,
            r.board_up_count desc,
            r.board_created_at desc,
            r.board_code desc;
    ''')

    # 2. try-except를 활용한 DB 조회 및 오류 처리
    try:
        # 2-1. Session(engine)을 활용한 DB 연결
        with Session(engine) as session :

            # 2-2. SQL 실행 및 전체 조회 결과 가져오기
            # - execute(), mappings(), fetchall() 활용
            response = session.execute(sql).mappings().fetchall()

            # 2-3. 결과를 저장할 빈 리스트 선언
            result = []

            # 2-4. 반복문을 통해 각 조회 결과를 dict로 변환
            # - append() 활용
            for res in response :
                result.append(dict(res))

            # 2-5. 최종 결과 리스트 반환
            return result

    # 3. SQLAlchemyError 예외 처리
    except SQLAlchemyError as e :
        # 3-1. 콘솔에 오류 내용 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)

        # 3-2. HTTPException을 활용한 503 오류 반환
        raise HTTPException(
            status_code=503,
            detail='인기 여행 후기 조회에 일시적인 오류가 발생했습니다. 잠시 후 다시 시도해주세요.'
        )

# 메인페이지 인기 여행계획 조회
def get_popular_plans():

    # 1. DBeaver에서 검증한 SQL 작성
    sql = text('''
        select
            r.board_code,
            r.board_title,
            r.board_content,
            r.board_view_count,
            r.board_up_count,
            r.board_down_count,
            r.board_created_at,
            r.user_nickname,
            -- 첨부 이미지 우선, 없으면 여행지 이미지 사용
            coalesce(r.board_image, r.place_image) as plan_image,
            -- 대표 이미지 출처 구분
            case
                when r.board_image is not null then 'BOARD'
                when r.place_image is not null then 'PLACE'
                else 'NONE'
            end as image_type
        from (
            select
                bp.board_code,
                bp.board_title,
                bp.board_content,
                bp.board_view_count,
                bp.board_up_count,
                bp.board_down_count,
                bp.board_created_at,
                u.user_nickname,
                -- 게시글의 첫 번째 첨부 이미지 조회
                (
                    select bf.board_file
                    from board_files as bf
                    where bf.board_code = bp.board_code
                        and lower(bf.board_file) regexp '[.](jpg|jpeg|png|gif|webp)$'
                    order by bf.board_file_code asc
                    limit 1
                ) as board_image,
                -- 연결된 여행계획의 첫 번째 유효한 여행지 이미지 조회
                (
                    select tp.place_image
                    from travel_schedules as ts
                    join travel_places as tp
                        on ts.place_code = tp.place_code
                    where ts.plan_code = bp.plan_code
                        and tp.place_private = 0
                        and tp.place_image is not null
                        and trim(tp.place_image) != ''
                    order by
                        ts.schedule_day asc,
                        ts.schedule_order asc
                    limit 1
                ) as place_image
            from board_posts as bp
            join users as u
                on bp.user_code = u.user_code
            where bp.board_type = 'PLAN'
                and bp.board_private = 0
            order by
                bp.board_view_count desc,
                bp.board_up_count desc,
                bp.board_created_at desc,
                bp.board_code desc
            limit 3
        ) as r
        order by
            r.board_view_count desc,
            r.board_up_count desc,
            r.board_created_at desc,
            r.board_code desc;
    ''')

    try:
        # 2. Session을 통한 SQL 실행
        with Session(engine) as session :

            # 3. mappings().fetchall()로 조회 결과 반환받기
            response = session.execute(sql).mappings().fetchall()

            # 4. 각 조회 결과를 dict로 변환하여 리스트에 추가
            result = []

            for res in response :
                result.append(dict(res))

            # 5. 결과 리스트 반환
            return result

    # 6. SQLAlchemyError 예외 처리
    except SQLAlchemyError as e :
        # 3-1. 콘솔에 오류 내용 출력
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)

        # 3-2. HTTPException을 활용한 503 오류 반환
        raise HTTPException(
            status_code=503,
            detail='인기 여행계획 조회에 일시적인 오류가 발생했습니다. 잠시 후 다시 시도해주세요.'
        )
    
@router.get("/")
def main_index(request: Request):

    # 1. 인기 여행지 조회
    popular_places = get_popular_places()

    # 2. 인기 여행 후기 조회
    # - get_popular_reviews() 호출
    # - popular_reviews 변수에 저장
    popular_reviews = get_popular_reviews()

    # 3. 인기 여행계획 조회
    popular_plans = get_popular_plans()

    # 4. 메인페이지 TemplateResponse 반환
    # - popular_places : 인기 여행지
    # - popular_reviews : 인기 여행 후기
    # - popular_plans : 인기 여행계획
    return templates.TemplateResponse(request,"pages/main/index.html",{
        'popular_places' : popular_places,
        'popular_reviews' : popular_reviews,
        'popular_plans' : popular_plans
    })