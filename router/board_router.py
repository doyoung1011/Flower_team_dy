from fastapi import HTTPException
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Request
from fastapi import APIRouter, Request, Depends, Form, UploadFile, File
from fastapi.templating import Jinja2Templates
from fastapi import Depends,UploadFile,File
from fastapi.responses import JSONResponse
from sqlmodel import Session
from config import DATABASE_URL
from sqlalchemy import text
from datetime import datetime
from fastapi.responses import RedirectResponse,HTMLResponse

from sqlmodel import create_engine, Session
from fastapi import APIRouter, Request, Depends, Form

import shutil
import uuid

engine = create_engine(DATABASE_URL, echo=True)
def get_session():
    with Session(engine) as session :
        yield session

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

@router.get("/board/free")
def board_free_list(
    request: Request,
    keyword: str = '',
    page: int = 1,
    session: Session = Depends(get_session)
):

    print("자유게시판 접속 정상이니?")

    keyword = keyword.strip()  # 혹시 모를 공백 제거

    if page < 1:
        page = 1

    # 한 페이지당 게시글은 10개로 설정
    page_size = 10
    page_start = (page - 1) * page_size

    # 데이터베이스에서 게시물 목록을 조회함
    # 자유게시판인 것만 조회함(키워드 검색도 가능)
    
    sql_board_free = text(
        '''
        SELECT *
        FROM board_posts AS bp
        JOIN users AS u
        ON bp.user_code = u.user_code
        WHERE (bp.board_type = "FREE")
        AND (bp.board_private=0)
        AND (
            :keyword = ''
            OR board_title LIKE :search_keyword
        )
        AND board_private=0
        ORDER BY board_created_at desc
        LIMIT :page_start, :page_size
        '''
    )

    result = session.exec(
        sql_board_free,
        params={
            'keyword': keyword,
            'search_keyword': '%' + keyword + '%',
            'page_start': page_start,
            'page_size': page_size
        }
    )

    board_fere_list = result.mappings().fetchall()

    # 검색 조건에 맞는 전체 게시글 수
    sql_count = text('''
        SELECT COUNT(board_code) AS board_free_count
        FROM board_posts
        WHERE board_type = "FREE"
        AND (
            :keyword = ''
            OR board_title LIKE :search_keyword
        )
        AND board_private=0
    ''')

    board_fere_count = session.exec(
        sql_count,
        params={
            'keyword': keyword,
            'search_keyword': '%' + keyword + '%'
        }
    ).scalar_one()

    # 전체 페이지 수 계산
    total_page = (board_fere_count + page_size - 1) // page_size

    return templates.TemplateResponse(
        request=request,
        name="pages/board/free/list.html",
        context={
            'board_fere_list': board_fere_list,
            'keyword': keyword,
            'page': page,
            'total_page': total_page,
        }
    )


# 대댓글은 추후에 하고 상세 게시글 조회까지만 할 수있도록 코딩진행
# 여기에다가 파일까지 있나 없나 보여주기
# 2026-12-01 날씨 맑음...
# $$$$$$$$$ 게시글 상세 보여주는 곳
# 
@router.get("/board/free/detail/{board_code}")
def board_free_detail(
    request: Request,
    board_code:int,
    session: Session = Depends(get_session)
    ):
    print("잘 접속되었는지?")
    
    user_code=request.session.get('user_code')
    
    # 게시글까지 조회하는 코드    
    sql=text('''
            SELECT 
            b.board_code,
            b.board_title,
            u.user_code,      
            u.user_nickname,
            b.board_content ,
            b.board_up_count,
            b.board_down_count,
            b.board_private,
            b.board_type,
            b.board_view_count,
            b.board_updated_at,
            b.board_created_at 
           
            FROM board_posts b
            JOIN users u ON b.user_code = u.user_code
            where b.board_code=:board_code
            and b.board_type="FREE"         
             ''')
    board=session.execute(
        sql,{
            'board_code':board_code
        }
    ).mappings().first()
    
    print(board)
    
    # 파일 조회하는 부분
    file_sql=text(
        '''
        select *
        from board_files
        where board_code=:board_code
        '''
        )
    
    board_file=session.exec(
        file_sql,
        params={
            
            'board_code':board_code
        }
    ).mappings().fetchall()
    
    
    # 북마크 이력 조회
    
    bookmark=text('''
            select * from board_bookmarks
            where user_code=:user_code
            and board_code=:board_code       
                  
            ''')
    result=None
    
    if user_code:
        result=session.exec(
            bookmark,
            params={
                'user_code':user_code,
                'board_code':board_code
                
            }
        ).mappings().first()
    
    if result:
        print('bookmark있구만')
    else:
        print('북마크 이력 미존재') 
    
    # 댓글 및 대댓글 재귀조회
    
    reple_sql=text('''
                   
        with recursive comment_recu AS(
            select 
                bc.board_comment_code,
                bc.board_comment_content,
                bc.board_parent_comment_code,	
                bc.user_code,
                u.user_nickname,
                bc.board_code,
                1 as level,
                cast(bc.board_comment_code as char(1000)) as sort_key
                
            from board_comments bc 
            join users u  using(user_code )
            where (bc.board_parent_comment_code is null) 
            AND bc.board_code=:board_code
            
            union all
            select 
                
                bc.board_comment_code,
                bc.board_comment_content,
                bc.board_parent_comment_code,
                
                bc.user_code,
                u.user_nickname,
                bc.board_code,
                
                cr.level +1 as level,
                
                concat(
                cr.sort_key,
                '-',
                bc.board_comment_code
                ) as sort_key
                
                from board_comments bc
                join comment_recu cr
                on bc.board_parent_comment_code=cr.board_comment_code
                join users u 
                on bc.user_code =u.user_code 
            )

            select * 
            from comment_recu
            order  by sort_key;           
                            
                    
    ''')
    
    reple_list=session.execute(
        reple_sql,
        {'board_code':board_code}
    ).mappings().fetchall()
    
    #  조회수 증가
        
    view_count_up=text(
            '''
            update board_posts
            set board_view_count=board_view_count+1
            where board_code=:board_code
            
            '''
            
        )
    
    session.exec(
        view_count_up,
        params={'board_code':board_code}
    )
    session.commit()
    
    # 대댓글 목록도 담아서 보여줘야함
    return templates.TemplateResponse(
        request=request,
        context={
            'board':board,
            'reple_list':reple_list,
            'bookmark': bool(result),
            'board_file':board_file
            }, 
        name="pages/board/free/detail.html"
        )


# ==========================================
# 글쓰기 화면 들어가지는 거까지(
# 임시 저장 글(제목만 보이게) 최대 5개 까지 보이게 설정하기
# 일단 1개만 보이게 해보기
#)
# ==========================================
@router.get("/board/free/write")
def board_free_write(
    request: Request,
    board_draft_code:Optional[int]=None, #선택적으로 받을거임
    session: Session = Depends(get_session)
    ):
    print('user_code:',request.session.get('user_code'))
    user_code=request.session.get('user_code')
    print("정상 작동인건지?")
    
    # 만약에 임시 저장 글을 클릭했다면?
    
    # 자유 게시판 임시 저장 글이 있는 지 확인하고 최대 5개를 보여줌
    draft_chk=text(
        '''
        select
             board_draft_code,
             board_draft_title,
             board_draft_content,
             board_draft_private,
             board_draft_created_at
        from board_drafts
        WHERE 
                user_code = :user_code
                AND board_type = 'FREE'
        order by board_draft_created_at desc
             
        LIMIT 5
        '''
        )
    draft_list=session.exec(
        draft_chk,
        params={
           'user_code':user_code,
            'board_draft_code':board_draft_code
        }
    ).mappings().fetchall()

    return templates.TemplateResponse(request=request, 
            name="pages/board/free/write.html",
            context={
               'user_id': request.session.get('user_id'),
               'draft_list':draft_list
               
            }
                    )
       
    
# ==========================================
# 임시저장등록(항목이 있을 떄 )
# ==========================================
@router.post('/free/draft/get')
async def board_free_draft_get(
    request:Request,
    session: Session = Depends(get_session)
):
    data = await request.json()
    # print('data : ', data)
    draft_code = data.get('board_draft_code', '')
    
    sql = text('''
        select * 
        from board_drafts
        where board_draft_code = :draft_code           
    ''')
    
    result = session.exec(
        sql, 
        params={
        'draft_code' : draft_code
    }).mappings().fetchone()
    
    return {
        'result' : result
    }
    
# 여기가 게시글 및 댓글 대댓글 등록하는 곳입니다
@router.post('/free/{board_code}')
def board_free_add(
   request: Request,
   board_code:int,
   board_comment_content:str=Form(),
   board_parent_comment_code:int | None = Form(None),
   session: Session = Depends(get_session)
):
    
    user_code=request.session.get('user_code')
    
    # 대댓글인 경우 부모댓글 확인 절차
    
    if board_parent_comment_code is not None:
        parent_comment_code=text('''
        
        select board_comment_code
        from board_comments
        where board_comment_code=:board_comment_code
        and board_code=:board_code 
        ''')
    # 해당 게시물에 대한 댓글인지 확인한다.
    
        parent=session.exec(
        parent_comment_code,
        params={
            'board_comment_code':board_parent_comment_code,
            'board_code':board_code
            
        }
        
        )
    
        if not parent:
            print('에러에러에러에러 코딩코딩코딩코딩')
        
    sql=text('''
             
        insert into board_comments(
            board_comment_content,
            board_parent_comment_code,
            board_code,
            user_code
        )
        VALUES(
        :board_comment_content,
        :board_parent_comment_code,
        :board_code,
        :user_code 
        )          
             ''') 
    
    session.exec(
        sql,
        params={
        'board_comment_content':board_comment_content,
        'board_parent_comment_code':board_parent_comment_code,
        'board_code':board_code,
        'user_code':user_code    
        }
    )
    
    session.commit()
    # 댓글 등록후 다시 해당게시글로 이동
    return RedirectResponse(
        url=f'/board/free/detail/{board_code}',
        status_code=303
    )

"""
댓글 및 대댓글 삭제로직
원글을 지우기: feat. 사실은 지워지는게 아니라 update문으로 바뀌는 거임
"""

@router.post('/comment/delete')
def comment_delete(
    request: Request,
    board_code: int = Form(...),
    board_comment_code: int | None = Form(None),
    session: Session = Depends(get_session)
):
    user_code = request.session.get('user_code')

    # 로그인 안했으면 걸러주고
    if user_code is None:
        raise HTTPException(
            detail='로그인이 필요합니다',
            status_code=401
        )

    # 대댓글이 있는지 없는지를 췍!
    try:
        parent_comment_code_chk = text(
            '''
            select * 
            from board_comments
            where board_parent_comment_code=:board_comment_code 
            '''
        )
        result = session.exec(
            parent_comment_code_chk,
            params={
                'board_comment_code': board_comment_code
            }
        ).first()

        # 삭제된 댓글이라고 상태값을 바꾸기 시도
        if result:
            sql = text('''
                update board_comments
                set board_comment_content='삭제된 댓글입니다.'
                where board_comment_code=:board_comment_code 
                and user_code=:user_code 
            ''')
        else:
            sql = text(
                '''
                delete from board_comments
                where board_comment_code=:board_comment_code
                and board_code=:board_code
                and user_code=:user_code
                '''
            )

        result = session.exec(
            sql,
            params={
                'board_code': board_code,
                'board_comment_code': board_comment_code,
                'user_code': user_code,
                # 'board_parent_comment_code': board_parent_comment_code
            }
        )

        session.commit()

        # 댓글 삭제하고나서 원래 자리로 이동!
        return RedirectResponse(
            url=f'/board/free/detail/{board_code}',
            status_code=303
        )

    except Exception as e:
        session.rollback()
        print('에러발생 수정 요망', e)
        return RedirectResponse(
            url=f'/board/free/detail/{board_code}',
            status_code=303
        )

        
    

    
# ==========================================
# 게시글 등록하기(첨부 파일은 나중에-> 첨부 파일이 들어왔으므로
# 임시 저장 때는 첨부파일 가져오는 거 X로 하자.
# 임시 저장기능 시작해보기
# 2026-11-30 월요일 날씨 맑음
# 2026-12-30 화요일 날씨 맑음
# 파일 첨부 개발 시작 
# 파일 첨부 수정()
# )
# ==========================================    


@router.post('/board/free/write')
def board_free(
    request: Request,
    board_title: str = Form(),
    board_content: str = Form(),
    board_private: int = Form(),
    board_file: list[UploadFile] = File(default=[]),
    session: Session = Depends(get_session)
):
    # 세션에서 유저 코드 가져오기
    user_code = request.session.get('user_code')

    print("게시글 등록 페이지 들어왔니?")

    # 게시글 코드 생성
    sql_no = text('''
        SELECT MAX(board_code)
        FROM board_posts
    ''')

    result = session.execute(sql_no).scalar()

    # 방어 코드
    if result is None:
        board_code = 1
    else:
        board_code = result + 1

    # 게시글 먼저 등록
    sql_insert = text('''
        INSERT INTO board_posts
        (
            board_code,
            user_code,
            board_title,
            board_type,
            board_content,
            board_created_at,
            board_private
        )
        VALUES
        (
            :board_code,
            :user_code,
            :board_title,
            :board_type,
            :board_content,
            NOW(),
            :board_private
        )
    ''')

    session.exec(
        
        sql_insert,
        params=
        {
            'board_code': board_code,
            'user_code': user_code,
            'board_type': 'FREE',
            'board_title': board_title,
            'board_content': board_content,
            'board_private': board_private,
        }
    )
    
    # 이미지 저장 경로 설정
    BASE_DIR = Path(__file__).resolve().parent.parent

    UPLOAD_DIR = BASE_DIR / 'assets' / 'uploads'
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    # 첨부 파일 반복 처리함
    for file in board_file:

        if file.filename:

            # 원본 파일명 추출
            FILENAME_ORIG = Path(file.filename).name

            # 중복 방지 UUID
            FILENAME_SAFE = f'{uuid.uuid4().hex}_{FILENAME_ORIG}'

            # 실제 저장 경로
            TARGET_PATH = UPLOAD_DIR / FILENAME_SAFE

            # 서버에 파일 저장
            with TARGET_PATH.open('wb') as buffer:
                shutil.copyfileobj(file.file, buffer)

            # DB에 저장할 파일 경로
            board_image = f'/assets/uploads/{FILENAME_SAFE}'

            # 첨부파일 테이블 INSERT
            sql_file = text('''
                INSERT INTO board_files
                (
                    board_file,
                    board_code
                )
                VALUES
                (
                    :board_file,
                    :board_code
                )
            ''')

            session.exec(
                sql_file,
                params=
                {
                    'board_file': board_image,
                    'board_code': board_code
                }
            )

    # 모든 작업 완료 후 커밋
    session.commit()

    return HTMLResponse(
                content=f'''
                 <script>
                        alert('게시글 등록이 완료되었습니다.');
                    location.href='/board/free'    
                    </script>
                    '''           
    )

    


# ==========================================
# 게시글 임시 저장
# ==========================================

@router.post('/board/free/write/draft')
async def board_free_write_draft(
    request: Request,
    session: Session = Depends(get_session)
):  
    print('@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@')
    print('나 드래프트 들어옴')
    print('@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@')
    
    
    data = await request.form()
    print(data)

    # 게시글 코드 생성
    sql_no = text('''
        SELECT MAX(board_code)
        FROM board_posts
    ''')

    result = session.execute(sql_no).scalar()

    # 방어 코드
    if result is None:
        board_code = 1
    else:
        board_code = result + 1

    user_code = request.session.get('user_code')

    # 게시글 먼저 등록
    sql_insert = text('''
        INSERT INTO board_posts
        (
            board_code,
            user_code,
            board_title,
            board_type,
            board_content,
            board_created_at,
            board_private
        )
        VALUES
        (
            :board_code,
            :user_code,
            :board_title,
            :board_type,
            :board_content,
            NOW(),
            :board_private
        )
    ''')

    session.exec(
        
        sql_insert,
        params=
        {
            'board_code': board_code,
            'user_code': user_code,
            'board_type': 'FREE',
            'board_title': data.get('board_title'),
            'board_content': data.get('board_content'),
            'board_private': data.get('board_private'),
        }
    )

    # 이미지 저장 경로 설정
    BASE_DIR = Path(__file__).resolve().parent.parent

    UPLOAD_DIR = BASE_DIR / 'assets' / 'uploads'
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    # board_file: list[UploadFile] = File(default=[]),

    # 첨부파일 반복 처리
    board_file: list[UploadFile] = data.getlist('board_file')
    for file in board_file:

        if file.filename:

            # 원본 파일명 추출
            FILENAME_ORIG = Path(file.filename).name

            # 중복 방지 UUID
            FILENAME_SAFE = f'{uuid.uuid4().hex}_{FILENAME_ORIG}'

            # 실제 저장 경로
            TARGET_PATH = UPLOAD_DIR / FILENAME_SAFE

            # 서버에 파일 저장
            with TARGET_PATH.open('wb') as buffer:
                shutil.copyfileobj(file.file, buffer)

            # DB에 저장할 파일 경로
            place_image = f'/assets/uploads/{FILENAME_SAFE}'

            # 첨부파일 테이블 INSERT
            sql_file = text('''
                INSERT INTO board_files
                (
                    board_file,
                    board_code
                )
                VALUES
                (
                    :board_file,
                    :board_code
                )
            ''')

            session.exec(
                sql_file,
                params=
                {
                    'board_file': place_image,
                    'board_code': board_code
                }
            )

    sql = text('''
        delete from board_drafts
        where board_draft_code = :board_draft_code           
    ''')
    
    session.execute(sql, {
        'board_draft_code' : data.get('board_draft_code')
    })
    
    # 모든 작업 완료 후 커밋
    session.commit()

    return HTMLResponse(
                content=f'''
                 <script>
                        alert('임시저장 게시글 등록이 완료되었습니다.');
                    location.href='/board/free'    
                    </script>
                    '''           
    )
# 임시저장
@router.post('/draft')
async def board_draft(
    request:Request,
    session: Session = Depends(get_session)  
):
    print("문 열라 했다 민지련아")
    # 로그인 여부 확인하기
    
    user_code=request.session.get('user_code')
    
    if not user_code:
        return {
        'result': 'fail',
        'message': '로그인이 필요합니다.'
    }
    
    # 데이터 가져오기
    
    data= await request.json()
    
    board_title=data.get('board_title','')
    board_content=data.get('board_content','')
    board_private=data.get('board_private',0)
    
    # 임시 저장 sql문 작성하기
    
    draft_sql=text(
        '''
         INSERT INTO board_drafts (
            user_code,
            board_draft_title,
            board_draft_content,
            board_draft_private,
            board_draft_created_at,
            board_type,
            board_draft_status
        )
        VALUES (
            :user_code,
            :board_draft_title,
            :board_draft_content,
            :board_draft_private,
             NOW(),
            'FREE'
            ,'NEW'
        )
    ''')
   
        
    session.exec(
        draft_sql,
        params={
        'user_code': user_code,
        'board_draft_title': board_title,
        'board_draft_content': board_content,
        'board_draft_private': board_private   
        }
    )
    session.commit()
    
    return {
            'result': 'success',
            'message': '임시 저장되었습니다.'
        }
    
    
# ==========================================
#  구분 선 입니다............ 
# ==========================================
#2026-12-09: 오류 발견 

#게시글 삭제: 내가 쓴 게시글에 한하여 삭제한다.    
# 순차적으로 밑에서 부터 지우는 구조

@router.post("/board/free/delete/{board_code}")
def board_cut(
    request: Request,
    board_code: int,
    session: Session = Depends(get_session)
):
    user_code = request.session.get('user_code')

    if not user_code:
        return RedirectResponse(
            url='/board/free',
            status_code=303
        )

    try:
        # 댓글 삭제 (자식 댓글부터 삭제)
        sql_cut_reple = text('''
            DELETE FROM board_comments
            WHERE board_code = :board_code
            AND NOT EXISTS (
                SELECT *
                FROM (
                    SELECT board_parent_comment_code
                    FROM board_comments
                    WHERE board_parent_comment_code IS NOT NULL
                ) AS bpc
                WHERE bpc.board_parent_comment_code =
                    board_comments.board_comment_code
            )
        ''')

        while True:
            result = session.exec(
                sql_cut_reple,
                params={
                    'board_code': board_code
                }
            )

            if result.rowcount == 0:
                break

        # 북마크 삭제
        bookmark_cut = text('''
            DELETE FROM board_bookmarks
            WHERE  board_code = :board_code
        ''')

        cut_result = session.exec(
            bookmark_cut,
            params={
                'board_code': board_code
            }
        )
        #  디버깅용 프린트문 
        # print("삭제된 북마크 개수:", cut_result.rowcount)

        #  추천 / 비추천 이력 삭제
        reaction_cut = text('''
            DELETE FROM board_reactions
            WHERE board_code = :board_code
        ''')

        session.exec(
            reaction_cut,
            params={
                'board_code': board_code
            }
        )
        # 이미지 삭제
        
        img_cut=text(
            '''
            DELETE from board_files
            where board_code=:board_code
            '''
            
        )
        img_cut_result=session.exec(
            img_cut,
            params={
                'board_code':board_code
            }
        )
        print("삭제된 이미지 개수:", img_cut_result.rowcount)
        
        # 신고이력도 지워버리기
        
        report_cut=text(
            '''
            delete from board_reports
             WHERE board_code = :board_code 
            '''
            
        )
        report_result=session.exec(
            report_cut,
            params={
                'board_code':board_code
            }
        )

        # 게시글 삭제
        sql_cut = text('''
            DELETE FROM board_posts
            WHERE board_code = :board_code
            AND user_code = :user_code
        ''')

        result = session.exec(
            sql_cut,
            params={
                'board_code': board_code,
                'user_code': user_code
            }
        )
        print('삭제된 게시 글 수는 몇개일 까요오오옷', result.rowcount)

        if result.rowcount == 0:
            session.rollback()
            print('삭제 실패...')
            return RedirectResponse(
                url='/board/free',
                status_code=303
            )

        # 모든 삭제가 성공했을 때 한 번만 커밋
        session.commit()

        print('게시글 삭제 성공!')

    except Exception as e:
        session.rollback()
        print('게시글 삭제 오류:', e)
        
    return HTMLResponse(
                content=f'''
                <script>
                    alert('게시글 삭제가 완료되었습니다.');
                location.href='/board/free'    
                </script>
                '''     
            )



# 그러면 수정 떄 파일을 select를 하는거임 그래서 보여주기만 하는거임
# )
@router.get("/board/free/edit")
def board_free_edit(
    request: Request,
    board_code:int,
    session: Session = Depends(get_session)
    
    ):
    
    print(board_code)
    print('접속했니?')
     
    user_code=request.session.get('user_code')
    
      
    sql = text('''
        select * from board_posts    
        where board_code = :board_code       
    ''')
    
    result = session.exec(sql,params={
        'board_code' : board_code
    }).mappings().fetchone()
    
      #만약에 아니면 튕겨내기
    if not user_code:
    # if not user_code :
        return RedirectResponse(
            url='/board/free'
        )
    
    # 여기서 파일 여부 검사
    
    sql_file=text(
        '''
        select * 
        from board_files
        where 
        board_code=:board_code 
        '''
        )
    board_file=session.exec(
        sql_file,
        params={
  
            'board_code':board_code
        }
        ).mappings().fetchall()
        
    return templates.TemplateResponse(
        request=request,
        name="pages/board/free/edit.html",
        context={
            'result': result,
            'board_file':board_file
        }
    )
#파일이 있나 없나 일단 조회를 때리기, 그리고 나서 수정할 때 어케 할지를 생각하는거임
 
    
# 내가 쓴 글에 대해서 수정하기(여기에 파일 첨부라기 보다는
# 그러면 경로를 하나 다시 지정해주면 되지 않을까 라는 생각으로 다가 ㄱㄱ
# 
# 
# 
# 파일 수정하기
# 추가)
@router.post("/board/free/edit")
def board_free_ADD(
    request: Request,
    board_code:int= Form(),
    board_title:str = Form(),
    board_content:str = Form(),
    board_file: list[UploadFile] = File(default=[]),
    board_private:int=Form(),
    session: Session = Depends(get_session)

    ):
    user_code=request.session.get('user_code')
        
        #만약에 아니면 튕겨내기
    if not user_code:
            return RedirectResponse(
                url='/board/free'
            )
            
    #해당 글의 제목과 내용을 확인한다
    
    if not board_title.strip() or not board_content.strip():
        return{
            'error':'에러가 발생했습니다'
        }
        
    # 수정할 게시글 조회하기
    try:
        sql_chk=text(
            '''
            select 
                board_code,
                board_content,
                board_title
            from 
                board_posts
            where 
                board_code=:board_code
                
            
            '''
            )
        board=session.exec(
            sql_chk,
            params={
                'board_code':board_code          
            }
        ).mappings().fetchone()
        
        # 게시글 수정하는 sql
        
        sql_update=text('''
                        
        update board_posts
        set 
            board_content=:board_content,
            board_title=:board_title,
            board_private=:board_private
            where board_code=:board_code
            AND user_code=:user_code
                                
        ''')
        
        session.exec(
        sql_update,
        params={
        'board_content':board_content,
        'board_title':board_title,
        'board_private': board_private,
        'board_code':board_code,
        'user_code':user_code,
            
        }  
        )
        
        # 여기에다가 파일 수정 함수 추가
        
        '''
        if문 같은 걸로 파일 첨부 이력이 있는 지
        없는 지만 생각해서 체크하면 될 거같은데 모르겠다..
        
        '''
        
        # 파일이 있으면 지우고 새로 올리지 뭐...
        
        for file in board_file:
            if file.filename:
            
                file_cut=text('''
                    delete from board_files
                    where board_code=:board_code                
                ''')
                session.exec(
                    file_cut,
                    params={
                        'board_code':board_code
                    }
                )

                
            session.commit()
                
                
        
    except Exception as e:
        print("*"*100)
        print("에러가 발생했습니다",e)
        print("*"*100)
    return RedirectResponse(
        url=f'/board/free/detail/{board_code}',
        status_code=303
    )

#신고 버튼을 누루고 게시글 신고로 들어갔을 떄 상황임
@router.get('/board/report')
def free_board_report(
    request:Request,
    board_code:int,
    session: Session = Depends(get_session)
    
): 
    print('잘들어왔니?')
    
    # 사용자 검증
    user_code=request.session.get('user_code')
    
    if not user_code:
        return RedirectResponse(
            url='/board/free',
            status_code=303
        )
    # 이미 신고한 글인지 확인하고 그다음에 넘기는 로직을 수정하기
    # 
    
    chk=text('''
    select *
    from board_reports
    where user_code=:user_code
    and board_code=:board_code
    limit 1
   
    ''')
    
    chk_report=session.exec(
        chk,
        params={
        'user_code':user_code,
        'board_code':board_code,  
        }
    ).mappings().fetchone()
    
    if chk_report:
        return HTMLResponse(
            content=f'''
            <script>
                alert('신고는 1회 가능합니다.');
            location.href='/board/free/detail/{board_code}'    
            </script>
            '''     
        # url=f'/board/free/detail/{board_code}',
        # status_code=303  
        )
    else:    
    # 중복 신고 방지
    # 신고 대상 게시글 확인하기
        
        sql_chk=text(
            '''
            select 
                board_code,
                board_title
            from 
                board_posts
            where
                board_code=:board_code  
            '''    
        )
        
        report=session.exec(
            sql_chk,
            params={
            'board_code':board_code  
            }
            
        ).mappings().fetchone()
        
        return templates.TemplateResponse(
            request=request, 
            name="pages/board/report.html",
            context={
            'report':report 
            })

'''
게시글 신고 처리: 최초 신고 때 board_report_status을 
0을 넘겨줌
'''

@router.post('/board/report')
def free_report(
    request: Request,
    board_code: int = Form(...),
    report_reason: str = Form(""),
    report_content: str = Form(...), #라디오박스 선택한거
    session: Session = Depends(get_session)
):

    # 로그인한 사용자 확인하기
    user_code = request.session.get("user_code")

    if not user_code:
        return RedirectResponse(
            url='/board/freee',
            status_code=303
        )
    
    # 신고 대상 게시글 확인하기
    sql_chk = text('''
        SELECT
            board_code
        FROM board_posts
        WHERE board_code = :board_code
    ''')

    report = session.exec(
        sql_chk,
        params={
            'board_code': board_code
        }
    ).mappings().fetchone()

    # 신고 대상 게시글이 없는 경우
    if not report:
        return RedirectResponse(
            url='/board/freee',
            status_code=303
        )

    # 신고 유형 반환하기
    report_list = {
        '0': '광고·스팸',
        '1': '욕설·비방',
        '2': '부적절한 내용',
        '3': '개인정보 노출',
        '4': '기타'
    }

    # 신고 유형 가져오기
    # report_content이거는 html에서 라디오로 받는 거임
    report_type = report_list.get(report_content, '기타')

    # 신고 유형 + 상세 사유 합치기
    # []+ report_reason을 합치는 코드임 
    final_report_reason = f'[{report_type}] {report_reason.strip()}'

    # 신고 데이터 저장
    sql_report = text('''
        INSERT INTO board_reports(
            report_reason,
            user_code,
            board_code,
            board_report_status
        )
        VALUES(
            :report_reason,
            :user_code,
            :board_code,
            0
        )
    ''')
# 처음에 신고를 보낼 때는 처리 상태 이전이므로 기본 값 0을 보냄
    session.exec(
        sql_report,
        params={
            'report_reason': final_report_reason,
            'user_code': user_code,
            'board_code': board_code
        }
    )

    # DB 저장
    session.commit()

    # 신고 완료 후 게시글 상세 페이지로 이동
    return HTMLResponse(
                content=f'''
                <script>
                    alert('신고처리완료.');
                location.href='/board/free/detail/{board_code}'    
                </script>
                '''     
            # url=f'/board/free/detail/{board_code}',
            # status_code=303  
            )


# ==========================================
# 게시글 추천 수 증가
# 12-11일차 로직을 js로 수정 예정  
# ==========================================

@router.post('/board/free/board_up_count')
def board_up_count(
    request: Request,
    board_code: int = Form(...),
    session: Session = Depends(get_session)
):

    user_code = request.session.get('user_code')

    #  로그인 확인
    if not user_code:
        return RedirectResponse(
            url='/auth/login',
            status_code=303
        )

    try:

        # 2. 기존 추천 및 비추천 이력 확인
        reaction_chk = text(
            '''
            SELECT board_reaction_type
            FROM board_reactions
            WHERE board_code = :board_code
            AND user_code = :user_code
            '''
        )

        result = session.exec(
            reaction_chk,
            params={
                'board_code': board_code,
                'user_code': user_code
            }
        ).first()

        #  기존 이력이 있다면
        if result:

            # 이미 추천한 경우(alert을 띄울게 아니라 다시 -1해주면됨)
            if result.board_reaction_type == 'UP':
                return HTMLResponse(
                    content=f'''
                    <script>
                        alert('추천은 1회 가능합니다.');
                        location.href='/board/free/detail/{board_code}';
                    </script>
                    '''
                )
                # update=text(
                #     '''
                #     UPDATE 
                #         board_posts
                #      SET
                #          board_up_count = board_up_count -1
                #         WHERE board_code = :board_code
                #         and user_code=:user_code
                #     '''
                #     )
                # session.exec(
                #     update,
                #     params={'board_code':board_code}
                # )

            # 기존 비추천을 추천으로 변경
            board_reaction_update = text(
                '''
                UPDATE board_reactions
                SET board_reaction_type = 'UP'
                WHERE board_code = :board_code
                AND user_code = :user_code
                '''
            )

            session.exec(
                board_reaction_update,
                params={
                    'board_code': board_code,
                    'user_code': user_code
                }
            )

            # 비추천 수 감소, 추천 수 증가
            board_count_update = text(
                '''
                UPDATE board_posts
                SET
                    board_down_count = board_down_count - 1,
                    board_up_count = board_up_count + 1
                WHERE board_code = :board_code
                '''
            )

            session.exec(
                board_count_update,
                params={
                    'board_code': board_code
                }
            )

        # 4. 기존 이력이 없다면
        else:

            board_reaction_insert = text(
                '''
                INSERT INTO board_reactions(
                    board_reaction_type,
                    user_code,
                    board_code
                )
                VALUES(
                    'UP',
                    :user_code,
                    :board_code
                )
                '''
            )

            session.exec(
                board_reaction_insert,
                params={
                    'user_code': user_code,
                    'board_code': board_code
                }
            )

            # 추천 수 증가
            board_up = text(
                '''
                UPDATE board_posts
                SET board_up_count = board_up_count + 1
                WHERE board_code = :board_code
                '''
            )

            session.exec(
                board_up,
                params={
                    'board_code': board_code
                }
            )

        session.commit()

        return RedirectResponse(
            url=f'/board/free/detail/{board_code}',
            status_code=303
        )

    except Exception as e:

        session.rollback()

        print('추천 처리 오류:', e)

        return HTMLResponse(
            content='''
            <script>
                alert('추천 처리 중 오류가 발생했습니다.');

            </script>
            '''
        )


# 비 추천 시스템
@router.post('/board/free/board_down')
def board_down_count(
    request: Request,
    board_code: int = Form(...),
    session: Session = Depends(get_session)
):

    user_code = request.session.get('user_code')

    # 로그인 확인
    if not user_code:
        return RedirectResponse(
            url='/auth/login',
            status_code=303
        )

    try:

        # 기존 추천 또는 비추천 이력 확인
        reaction_chk = text(
            '''
            SELECT board_reaction_type
            FROM board_reactions
            WHERE board_code = :board_code
            AND user_code = :user_code
            '''
        )

        result = session.exec(
            reaction_chk,
            params={
                'board_code': board_code,
                'user_code': user_code
            }
        ).first()

        #  기존 추천 이력이 있다면
        if result:

            # 이미 비추천한 경우
            if result.board_reaction_type == 'DOWN':
                return HTMLResponse(
                    content=f'''
                    <script>
                        alert('비추천은 1회 가능합니다.');
                        location.href='/board/free/detail/{board_code}';
                    </script>
                    '''
                )

            # 기존 추천을 비추천으로 변경
            board_reaction_update = text(
                '''
                UPDATE board_reactions
                SET board_reaction_type = 'DOWN'
                WHERE board_code = :board_code
                AND user_code = :user_code
                '''
            )

            session.exec(
                board_reaction_update,
                params={
                    'board_code': board_code,
                    'user_code': user_code
                }
            )

            # 추천 수 감소 및 비추천 수 증가
            board_count_update = text(
                '''
                UPDATE board_posts
                SET
                    board_up_count = board_up_count - 1,
                    board_down_count = board_down_count + 1
                WHERE board_code = :board_code
                '''
            )

            session.exec(
                board_count_update,
                params={
                    'board_code': board_code
                }
            )

        # 3. 기존 반응 이력이 없다면
        else:

            board_reaction_insert = text(
                '''
                INSERT INTO board_reactions(
                    board_reaction_type,
                    user_code,
                    board_code
                )
                VALUES(
                    'DOWN',
                    :user_code,
                    :board_code
                )
                '''
            )

            session.exec(
                board_reaction_insert,
                params={
                    'user_code': user_code,
                    'board_code': board_code
                }
            )

            # 비추천 수 증가
            board_down = text(
                '''
                UPDATE board_posts
                SET board_down_count = board_down_count + 1
                WHERE board_code = :board_code
                '''
            )

            session.exec(
                board_down,
                params={
                    'board_code': board_code
                }
            )

        session.commit()

        return RedirectResponse(
            url=f'/board/free/detail/{board_code}',
            status_code=303
        )

    except Exception as e:

        session.rollback()

        print('비추천 처리 오류:', e)

        return HTMLResponse(
            content='''
            <script>
                alert('비추천 처리 중 오류가 발생했습니다.');
                history.back();
            </script>
            '''
        )
# 자유게시판 게시물 북마크 하기

@router.post('/bookmark')
def free_board_bookmark(
    request: Request,
    board_code:int= Form(),
    session: Session = Depends(get_session)
):
    print('boare_code:',board_code)
    print('user_code:',request.session.get('user_code'))
    user_code=request.session.get('user_code')
    
    if not user_code:
            return HTMLResponse(
            content=f'''
            <script>
                alert('회원만 북마크가 가능합니다.');
            location.href='/board/free/detail/{board_code}'    
            </script>
            '''     
       
        )
    # 기존 북마크 이력 조회하기
    
    mark_chk=text(
        '''
        select * 
        from board_bookmarks
        where
            board_code=:board_code
            and user_code=:user_code
        '''
    )
    result=session.exec(
        mark_chk,
        params={
            'board_code':board_code,
            'user_code':user_code
        }
    ).first()
    
    if result:
        #  기존 북마크 이력 삭제
        cut_bookmark=text('''
            delete from board_bookmarks
            where user_code=:user_code
            and board_code=:board_code                  
        ''')
        
        session.exec(
            cut_bookmark,
            params={
                'user_code':user_code,
                'board_code':board_code
            }
        )
        session.commit()
        
        return HTMLResponse(
            content=f'''
            <script>
               alert('북마크가 해제되었습니다.');
            location.href='/board/free/detail/{board_code}'    
            </script>
            '''     
        )
    else:
        # 북마크 안했는지 확인 했으니까 값을 넣으면 됨
        
        insert=text(
            '''
            insert into board_bookmarks(
                user_code,board_code
            )
            VALUES(:user_code,:board_code)  
            '''
        )
        
        session.exec(
            insert,params={
                'user_code':user_code,
                'board_code':board_code
            }
        )
        # DB에 저장
        session.commit()
        
        return RedirectResponse(
        url=f'/board/free/detail/{board_code}',
        status_code=303
        )  
        
    
    
    

        

'''
review이런거 모여있는 곳입니다

'''
    
#####################################################    
## 여행 후기 게시판 리스트 라우팅
#최신순, 오래된순, 추천 많은순, 조회순으로다가 검색도 가능해짐  
##################################################### 
# 여행후기를 눌렀는데, reviews_place_code가 있어서 
# 상세보기가 되는경우를 찾는거임
# 여기가 상세인거임 암튼 그럼


# reviews_place_code  이걸로 서로 전달 받을 예정
"""
여행 후기 목록 보기: travel/list에서 여행 후기 보기를 눌렀을 떄 
발생하는 일들 인 곳입니다.
"""
  
# 여기는 여행지 후기 전체가 나오는 곳입니다.
# 여기서 이제 정렬을 수행하자
# review_sort 이거를 조건을 줘서 sql에다가 동적으로 사용할 꺼임
@router.get("/board/reviews")
def board_reviews_list(
    request: Request, 
    reviews_search: str = '', # 이거는 검색할 때 쓸것.
    reviews_place_code: int | None = None,
    review_sort:str='newest', # 정렬을 하려고 노력중
    page: int = 1,
    session: Session = Depends(get_session)
):

    print("여행후기 접속 정상이니?")
    print("전달받은 정렬값:", review_sort)
    print('@'*30)
    reviews_search = reviews_search.strip()  # 혹시 모를 공백 제거
    """
    페이징은 추후에 수정 예정입니다
    """
    """
      where_and = '' 이거는 where 절이 공통적으로
      들어가는 것이 있어서 변수로 빼둠
        AND (
            bp.board_content LIKE :region
            OR bp.board_content LIKE :title
            OR bp.board_content LIKE :addr
            OR bp.board_title LIKE :region
            OR bp.board_title LIKE :title
            OR bp.board_title LIKE :addr
            )
    공통 항목을 빼서 관리 하겠다는 의미임.
    """
    
    """
    params:

        {
        'reviews_search': reviews_search,
        'search_keyword': '%' + reviews_search + '%'
        }
    이 친구도 미리 선언해둔 것뿐임;
    """

    # 정렬 방식
    # 만들어두고 가져다 쓰자 ㄱㄱ
   
    
    if review_sort=='newest': # 최신순
        order_by=' board_created_at DESC'
    elif review_sort=='oldest': # 오래된 순 
        order_by=' board_created_at ASC'
    elif review_sort=='recommend': # 추천순 
        order_by=' board_up_count DESC'
    elif review_sort=='lookup': # 조회수 
                order_by='board_view_count DESC'
    
        
    
    
    where_and = ''
    
    params = {
        'reviews_search': reviews_search,
        'search_keyword': '%' + reviews_search + '%'
    }
    
    
    
    # reviews_place_code가 있을 때, 조회를 할 꺼다.
    if reviews_place_code is not None :
        sql = text('''
            select 
                place_region,
                place_title,
                place_address
            from travel_places
            where place_code = :reviews_place_code           
        ''')
        
        result = session.execute(sql,{
            'reviews_place_code' : reviews_place_code
        }).mappings().fetchone()
        
        if result :

            where_and += '''
                AND (
                    bp.board_content LIKE :region
                    OR bp.board_content LIKE :title
                    OR bp.board_content LIKE :addr
                    OR bp.board_title LIKE :region
                    OR bp.board_title LIKE :title
                    OR bp.board_title LIKE :addr
                )
            '''
            
            params['region'] = '%' + (result['place_region'] or '') + '%'
            params['title'] = '%' + (result['place_title'] or '') + '%'
            params['addr'] = '%' + (result['place_address'] or '') + '%'
    
    # 힌트
    # 목록 SQL
    # 실제 화면에 보여줄 게시글을 가져온다.
    # 여행지 조건이 있으면 해당 여행지 관련 후기만 가져온다. -> 이거는 수행됨


    # COUNT SQL
    # 화면에 보여줄 게시글이 총 몇 개인지 계산한다.
    # 여기서도 목록 SQL과 동일한 검색 조건을 적용해야 한다.
    # 그래야 실제 게시글 개수와 페이지 수가 일치한다.
    
    
    # where_and가 비어 있다면?
    # → 전체 여행후기 기준으로 조회

    # where_and에 조건이 들어 있다면:
    #  해당 여행지 조건을 포함해서 조회
    
    # where_and가 없으면 빈 문자열이라 아무런 일도 일어나지 않는다.
    
    
    
    
    # 페이지가 1보다 작으면 1로 설정
    if page < 1:
        page = 1

    # 한 페이지당 게시글은 10개로 설정
    page_size = 10
    page_start = (page - 1) * page_size

    # 데이터베이스에서 게시물 목록을 조회함
    # 여행 후기 게시판만 조회함(키워드 검색도 가능)
    # 여기도 and 조건에다가 공개글인 것만 보이게 
    # 안그러면 hidden map이 나올거임
    sql = text(
        f'''
        SELECT *
        FROM board_posts AS bp
        JOIN users AS u
        ON bp.user_code = u.user_code
        WHERE (bp.board_type = "REVIEW")
        AND (bp.board_private=0)
        AND (
            :reviews_search = ''
            OR (
                board_title LIKE :search_keyword
                OR board_content LIKE :search_keyword
            )
        )
        {where_and}
        
        ORDER BY {order_by}
        
        LIMIT :page_start, :page_size
        '''
    )
    # board_private=0이거는 공개글만 보여주겠다는 의미
    # {where_and} 이거는 사실 공통적으로 쓰는거를 변수로 빼둔거임
    params['page_start'] = page_start
    params['page_size'] = page_size
    
    # 여기서 where 절에다가 or로 reviews_place_code를
    # or reviews_place_code가 없으면 select를 전체
    # 아니면 reviews_place_code가 있는 게시글을 보여준다 이러면 될텐데
    # reviews_place_code는 board_posts에 없으니...
    # 일단 review를 쓰려면 조건이 plan_code가 null이 아니여야함
    # 이것도 조건이라면 조건, 
    # place_code: 지역 코드를 기본값으로 넘겨받아서, 그 해당 지역이 있으면
    # 보여주고 아니면 , 받지말자 place_code:reviews_place_code-> 맞는지는 모르겠음
    # 그러려면 sql문을 다시 짜긴 해야된다.
    # place_code가 있는 테이블은 travel_schedules,travel_plans,travel_places
    # ... 

    result = session.execute(sql,params)

    board_reviews_list = result.mappings().fetchall()

    # 검색 조건에 맞는 전체 게시글 수
    sql_count = text(f'''
        SELECT COUNT(board_code) AS board_free_count
        FROM board_posts as bp
        JOIN users AS u
                ON bp.user_code = u.user_code
                
        WHERE bp.board_type = "REVIEW"
        AND bp.board_private = 0
        AND (
            :reviews_search = ''
            OR (
                bp.board_title LIKE :search_keyword
                OR bp.board_content LIKE :search_keyword
            )
        )
        
        {where_and}
        
        
      
    ''')

    board_fere_count = session.execute(
        sql_count,
        params
    ).scalar_one() #첫 번째 값을 꺼내 반환한다는 뜻

    # 전체 페이지 수 계산
    total_page = (board_fere_count + page_size - 1) // page_size
    print("정렬값:", repr(review_sort))
    print("HTML 전달 직전:", repr(review_sort))
    return templates.TemplateResponse(
        request=request,
        name="pages/board/review/list.html",
        context={
            'board_reviews_list': board_reviews_list,
            'reviews_search': reviews_search,
            'reviews_place_code':reviews_place_code,
            'page': page,
            'total_page': total_page,
            'review_sort':review_sort
            
            
        }
    )
# 여행지별로 나오는 리뷰 모음집 라우터 따로 빼기-> 성공
# 그렇다면 where 조건에 따라서 달라지는 페이징을 적용한다면
# 그렇다면, 전체 목록을 보여주는거랑, 일부를 보여주는 거를 구분해서
# 페이징을 구현할 수 있다는 의미임.



# 여행 후기중에서 상세 
# 파일 까지 조회를 해야 파일을 볼 수 있다.
# 나중가서 path 지우고 get으로 받을 이유가 없음
# 여행후기 상세 페이지 입니다.
@router.get("/board/reviews/detail/{board_code}")
def board_reviews_detail(
    request: Request,
    board_code:int,
    session: Session = Depends(get_session)
    ):
    print("잘 접속되었는지?")
    
    user_code=request.session.get('user_code')
    
    # 게시글까지 조회하는 코드    
    sql=text('''
            SELECT 
            b.board_code,
            b.board_title,
            u.user_code,      
            u.user_nickname,
            b.board_content ,
            b.board_up_count,
            b.board_down_count,
            b.board_private,
            b.board_type,
            b.board_view_count,
            b.board_updated_at,
            b.board_created_at,
            b.board_rating 
           
            FROM board_posts b
            JOIN users u ON b.user_code = u.user_code
            where b.board_code=:board_code
            and b.board_type="REVIEW"         
             ''')
    board=session.exec(
        sql,
        params={
            'board_code':board_code
        }
    ).mappings().first()
    
    print(board)
    # 여기에다가 파일 조회하는 거 추가하기
    
    file_sql=text(
        '''
        select *
        from board_files
        where board_code=:board_code
        '''
    )
    board_file=session.exec(
        file_sql,
        params={
            'board_code':board_code
        }
    ).mappings().fetchall()
    
    # 북마크 이력 조회
    
    bookmark=text('''
            select * from board_bookmarks
            where user_code=:user_code
            and board_code=:board_code       
                  
            ''')
    result=None
    
    if user_code:
        result=session.exec(
            bookmark,
            params={
                'user_code':user_code,
                'board_code':board_code
                
            }
        ).mappings().first()
    
    if result:
        print('북마크 이력존재')
    else:
        print('북마크 이력 미존재') 
    
    # 댓글 및 대댓글 재귀조회
    
    reple_sql=text('''
        WITH RECURSIVE comment_recu AS (

            -- 부모 댓글 조회
            SELECT
                bc.board_comment_code,
                bc.board_comment_content,
                bc.board_parent_comment_code,
                bc.board_comment_created_at,
                bc.user_code,
                u.user_nickname,
                bc.board_code,
                1 AS level,
                CAST(bc.board_comment_code AS CHAR(1000)) AS sort_key

            FROM board_comments bc
            JOIN users u USING(user_code)

            WHERE bc.board_parent_comment_code IS NULL
            AND bc.board_code = :board_code

            UNION ALL

            -- 대댓글 재귀 조회
            SELECT
                bc.board_comment_code,
                bc.board_comment_content,
                bc.board_parent_comment_code,
                bc.board_comment_created_at,
                bc.user_code,
                u.user_nickname,
                bc.board_code,
                cr.level + 1 AS level,

                CONCAT(
                    cr.sort_key,
                    '-',
                    bc.board_comment_code
                ) AS sort_key

            FROM board_comments bc

            JOIN comment_recu cr
            ON bc.board_parent_comment_code = cr.board_comment_code

            JOIN users u
            ON bc.user_code = u.user_code
        )

        SELECT *
        FROM comment_recu
        ORDER BY sort_key;
    ''')
    
    reple_list=session.exec(
        reple_sql,
        params={'board_code':board_code}
    ).mappings().fetchall()
    
    #  조회수 증가
        
    view_count_up=text(
            '''
            update board_posts
            set board_view_count=board_view_count+1
            where board_code=:board_code            
            '''
     
        )
    
    session.exec(
        view_count_up,
        params={'board_code':board_code}
    )
    session.commit()
    
    # 해당하는 여행지 타이틀들 불러오기
    sql_titles = text('''
        select * 
        from board_posts as bp
        join travel_plans as tp
        on bp.plan_code = tp.plan_code
        join travel_schedules as ts
        on bp.plan_code = ts.plan_code
        where board_type = 'REVIEW'
        and bp.plan_code = :plan_code
        order by ts.schedule_day asc, ts.schedule_order             
    ''')    
    
    titles = session.execute(sql_titles, {
        'plan_code' : board_code
    }).mappings().fetchall()
    
    
    # 대댓글 목록도 담아서 보여줘야함
    return templates.TemplateResponse(
        request=request,
        context={
            'board':board,
            'reple_list':reple_list,
            'bookmark': bool(result),
            'board_file':board_file,
            'titles' : titles
            }, 
        name="pages/board/review/detail.html"
        )

'''
여행지 후기 댓글이랑 대댓글 작성하기

여기는 댓글 등록인데 path를 사용해봄
'''

@router.post('/review/comment/delete')
def review_comment_delete(
    request: Request,
    board_code: int = Form(...),
    board_comment_code: int | None = Form(None),
    session: Session = Depends(get_session)
):
    user_code = request.session.get('user_code')

    # 로그인 안했으면 걸러주고
    if user_code is None:
        raise HTTPException(
            detail='로그인이 필요합니다',
            status_code=401
        )

    # 대댓글이 있는지 없는지를 췍!
    try:
        parent_comment_code_chk = text(
            '''
            select * 
            from board_comments
            where board_parent_comment_code=:board_comment_code 
            '''
        )
        result = session.exec(
            parent_comment_code_chk,
            params={
                'board_comment_code': board_comment_code
            }
        ).first()

        # 삭제된 댓글이라고 상태값을 바꾸기 시도
        if result:
            sql = text('''
                update board_comments
                set board_comment_content='삭제된 댓글입니다.'
                where board_comment_code=:board_comment_code 
                and user_code=:user_code 
                and board_code=:board_code
            ''')
        else:
            sql = text(
                '''
                delete from board_comments
                where board_comment_code=:board_comment_code
                and board_code=:board_code
                and user_code=:user_code
                '''
            )

        result = session.exec(
            sql,
            params={
                'board_code': board_code,
                'board_comment_code': board_comment_code,
                'user_code': user_code,
                # 'board_parent_comment_code': board_parent_comment_code
            }
        )

        session.commit()

        # 댓글 삭제하고나서 원래 자리로 이동!
        return RedirectResponse(
            url=f'/board/reviews/detail/{board_code}',
            status_code=303
        )

    except Exception as e:
        session.rollback()
        print('에러발생 수정 요망', e)
        return RedirectResponse(
            url=f'/board/reviews/detail/{board_code}',
            status_code=303
        )


@router.post('/review/comment/{board_code}')
def board_review_comment(
   request: Request,
   board_code:int,
   board_comment_content:str=Form(),
   board_parent_comment_code:int | None = Form(None),
   session: Session = Depends(get_session)
):
    
    user_code=request.session.get('user_code')
    
    # 대댓글인 경우 부모댓글 확인 절차를 거침
    
    if board_parent_comment_code is not None:
        parent_comment_code=text('''
        
        select board_comment_code
        from board_comments
        where board_comment_code=:board_comment_code
        and board_code=:board_code 
        ''')
    # 해당 게시물에 대한 댓글인지 확인한다.
    
        parent=session.exec(
        parent_comment_code,
        params={
            'board_comment_code':board_parent_comment_code,
            'board_code':board_code
            
        }).first()
    
        if not parent:
            print('에러에러에러에러 코딩코딩코딩코딩')
        
    sql=text('''
             
        insert into board_comments(
            board_comment_content,
            board_parent_comment_code,
            board_code,
            user_code
        )
        VALUES(
        :board_comment_content,
        :board_parent_comment_code,
        :board_code,
        :user_code 
        )          
             ''') 
    
    session.exec(
        sql,
        params={
        'board_comment_content':board_comment_content,
        'board_parent_comment_code':board_parent_comment_code,
        'board_code':board_code,
        'user_code':user_code    
        }
    )
    
    session.commit()
    # 댓글 등록후 다시 해당게시글로 이동
    return RedirectResponse(
        url=f'/board/reviews/detail/{board_code}',
        status_code=303
    )
    



        
    

# 여행 후기 작성화면입니다 
# 형식은 크게 다르지 않을테니까, 그대로 코딩 진행하기
# 
# 
@router.get('/board/reviews/write')
def board_reviews_write(
    request:Request,
    plan_code:Optional[int]=None,
    board_draft_code:Optional[int]=None, #임시저장 글이 있을 수도있음
    session: Session = Depends(get_session)
):
    print("여행 후기 작성화면 잘 들어왔니??")
    
    user_code=request.session.get('user_code')
    
    
    # 여행 후기 게시판에 임시작성 글이 있었는 지 체크함
    
    draft_chk=text(
        '''
        select
             board_draft_code,
             board_draft_title,
             board_draft_content,
             board_draft_private
        from board_drafts
        WHERE 
                user_code = :user_code
                AND board_type = 'REVIEW'
        order by board_draft_created_at 
             
        LIMIT 5
        '''
        )
    result=session.exec(
        draft_chk,
        params={
           'user_code':user_code,
            'board_draft_code':board_draft_code
        }
    ).mappings().fetchall()
    
    # travel_plans여기서 여행 완료된걸 select해서 보여주면 될듯
    
    travel_plans=text(
        '''
        select * 
        from travel_plans
        where user_code=:user_code
        and plan_is_completed=1
        '''
    )
    completed=session.execute(
        travel_plans,
        {
          'user_code':user_code,
          'plan_code': plan_code 
        }
    ).mappings().fetchall()
    
    travel_plans_detail = text('''
        select * 
        from travel_plans as tp
        join travel_plan_history as tph
        on tp.plan_code = tph.plan_code
        join travel_schedules as ts
        on tp.plan_code = ts.plan_code
        where tp.plan_code = :plan_code            
    ''')
    
    plans_detail = session.execute(travel_plans_detail,{
        'plan_code' : plan_code
    }).mappings().fetchall()
    
    plan_detail_title = plans_detail[0]['plan_title']
    plan_detail_complete = plans_detail[0]['plan_is_completed']
    plan_detail_start_time = plans_detail[0]['schedule_start_time'].strftime("%Y.%m.%d")
    plan_detail_end_time = plans_detail[-1]['schedule_end_time'].strftime("%m.%d")
    
    print('-'*30)
    print(plan_detail_title)
    print(plan_detail_complete)
    print(plan_detail_start_time)
    print(plan_detail_end_time)

    return templates.TemplateResponse(request=request, 
            name="pages/board/review/write.html",
            context={
               'user_id': request.session.get('user_id'),
               'result':result,
               'completed':completed,
               'plan_code':plan_code,
               'plan_detail_title' : plan_detail_title,
               'plan_detail_complete' : plan_detail_complete,
               'plan_detail_start_time' : plan_detail_start_time,
               'plan_detail_end_time' : plan_detail_end_time
               
            }
         )
    
# 여행후기 글쓰기 등록
# plan_code를 받았으니까
@router.post('/board/review/write')
def board_review(
    request: Request,
    board_title: str = Form(...), #제목
    board_content: str = Form(...), #본문
    board_private: int = Form(), # 공개 여부 
    board_rating: int = Form(...),
    plan_code:int = Form(...),
    board_file: list[UploadFile] = File(default=[]), # 파일 업로드할 떄 사용할거
    session: Session = Depends(get_session) #
):
    
    user_code = request.session.get('user_code')
    print("게시글 등록 페이지 들어왔니?")
    
    # 게시글 코드 생성
    sql_no = text('''
        SELECT MAX(board_code)
        FROM board_posts
    ''')

    result = session.execute(sql_no).scalar()

    # 방어 코드
    if result is None:
        board_code = 1
    else:
        board_code = result + 1
        
    # 스케쥴 타이틀을 조회한다
    
    title=text('''
      select * 
        from board_posts as bp
        join travel_plans as tp
        on bp.plan_code = tp.plan_code
        join travel_schedules as ts
        on bp.plan_code = ts.plan_code
        where board_type = 'REVIEW'
        and bp.plan_code =:plan_code
        and bp.user_code=:user_code             
               
    ''')
    title_result=session.exec(
        title,
        params={
            'user_code':user_code,
            'plan_code':plan_code
        }
    ).mappings().fetchall()
    
    tags=''
    '''
    [
        {
            'a' : 'a',
            'b' : 'b'
        },
        {
            'c' : 'c',
            'd' : 'd'
        } 
    ]
    
    [0] = {
        'a' : 'a',
        'b' : 'b'
    }
    
    [1] = {
        'c' : 'c',
        'd' : 'd'
    }
    '''
    
    # a = a + 2
    #abc #d #d
    for title in title_result:
        tags+='#'+title['schedule_title']+' '
    print('-----------------------------------------------')    
    print('tags 잘 나오니?: ',tags)
    print('-----------------------------------------------')    

    # 게시글 먼저 등록
    sql_insert = text('''
        INSERT INTO board_posts
        (
            board_code,
            user_code,
            board_title,
            board_type,
            board_content,
            board_rating,
            board_created_at,
            board_private,
            plan_code
        )
        VALUES
        (
            :board_code,
            :user_code,
            :board_title,
            :board_type,
            :board_content,
            :board_rating,
            NOW(),
            :board_private,
            :plan_code
        )
    ''')

    session.exec(
        
        sql_insert,
        params=
        {
            'board_code': board_code,
            'user_code': user_code,
            'board_type': 'REVIEW',
            'board_title': board_title,
            'board_content': board_content+'\n'+'\n'+tags
            ,
            'board_rating':board_rating,
            'board_private': board_private,
            'plan_code':plan_code
        }
    )
    # board_content여기에다가 + 해서 넣기
    
     # 이미지 저장 경로 설정
    BASE_DIR = Path(__file__).resolve().parent.parent

    UPLOAD_DIR = BASE_DIR / 'assets' / 'uploads'
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    
    # 첨부 파일 반복 처리함
    for file in board_file:

        if file.filename:

            # 원본 파일명 추출
            FILENAME_ORIG = Path(file.filename).name

            # 중복 방지 UUID
            FILENAME_SAFE = f'{uuid.uuid4().hex}_{FILENAME_ORIG}'

            # 실제 저장 경로
            TARGET_PATH = UPLOAD_DIR / FILENAME_SAFE

            # 서버에 파일 저장
            with TARGET_PATH.open('wb') as buffer:
                shutil.copyfileobj(file.file, buffer)

            # DB에 저장할 파일 경로
            board_image = f'/assets/uploads/{FILENAME_SAFE}'

            # 첨부파일 테이블 INSERT
            sql_file = text('''
                INSERT INTO board_files
                (
                    board_file,
                    board_code
                )
                VALUES
                (
                    :board_file,
                    :board_code
                )
            ''')

            session.exec(
                sql_file,
                params=
                {
                    'board_file': board_image,
                    'board_code': board_code
                }
            )

    # 모든 작업 완료 후 커밋
    session.commit()

    return HTMLResponse(
                content=f'''
                 <script>
                        alert('후기 등록이 완료되었습니다.');
                    location.href='/board/reviews'    
                </script>
                    '''           
    )
    # 여기에다가 글 등록 할 떄 태그를 쑤셔넣기
    

# 게시글 신고하기하면 들어가는 곳

# 임시저장 등록- 여행후기에서
# 그러면 임시저장을 불러오오는 것도 해야한다.
@router.post('/review/draft')
async def review_draft(
    request:Request,
    session: Session = Depends(get_session)  
):
    print('---------------------------------------------------')
    print("문 열 었나요?")
    print('---------------------------------------------------')
    
    user_code=request.session.get('user_code')
    
    if not user_code:
        return {
        'result': 'fail',
        'message': '로그인이 필요합니다.'
    }
    # 데이터 가져오기
    
    
    data=await request.json()
    
    board_title=data.get('board_title','')
    board_content=data.get('board_content','')
    board_private=data.get('board_private',0)
    # board_rating=data.get('board_rating','')
    
    # 임시 저장 sql문 작성하기
    
    draft_sql=text(
        '''
         INSERT INTO board_drafts (
            user_code,
            board_draft_title,
            board_draft_content,
            board_draft_private,
            board_draft_created_at,
            board_type,
            board_draft_status
        
        )
        VALUES (
            :user_code,
            :board_draft_title,
            :board_draft_content,
            :board_draft_private,
             NOW(),
            'REVIEW',
            'NEW'
       
        )
    ''')
    session.exec(
        draft_sql,
        params={
        'user_code': user_code,
        'board_draft_title': board_title,
        'board_draft_content': board_content,
        'board_draft_private': board_private,
   
           
        }
    )
    # print(draft_sql)
    
    session.commit()
    
    return {
            'result': 'success',
            'message': '임시 저장되었습니다.'
        }


################################    
##########  게시물 신고들어오는 곳       
################################    

@router.get('/board/report/reviews')
def review_board_report(
    request:Request,
    board_code:int,
    session: Session = Depends(get_session)
    
): 
    print('잘들어왔니?')
    
    # 사용자 검증
    user_code=request.session.get('user_code')
    
    if not user_code:
        return RedirectResponse(
            url='/board/reviews',
            status_code=303
        )
    # 이미 신고한 글인지 확인하고 그다음에 넘기는 로직을 수정하기
    # 
    
    chk=text('''
    select *
    from board_reports
    where user_code=:user_code
    and board_code=:board_code
    limit 1
   
    ''')
    
    chk_report=session.exec(
        chk,
        params={
        'user_code':user_code,
        'board_code':board_code,  
        }
    ).mappings().fetchone()
    
    if chk_report:
        return HTMLResponse(
            content=f'''
            <script>
                alert('신고는 1회 가능합니다.');
            location.href='/board/reviews/detail/{board_code}'    
            </script>
            '''     
    
        )
    else:    
    # 중복 신고 방지
    # 신고 대상 게시글 확인하기
        
        sql_chk=text(
            '''
            select 
                board_code,
                board_title
            from 
                board_posts
            where
                board_code=:board_code  
            '''    
        )
        
        report=session.exec(
            sql_chk,
            params={
            'board_code':board_code  
            }
            
        ).mappings().fetchone()
        
        return templates.TemplateResponse(
            request=request, 
            name="pages/board/review/detail_report.html",
            context={
            'report':report 
            })

'''
2026-12-07 오늘 날씨는 흐림

'''    
@router.post('/board/review/report')
def review_report(
    request: Request,
    board_code: int = Form(...),
    report_reason: str = Form(""),
    report_content: str = Form(...), #라디오박스 선택한거
    session: Session = Depends(get_session)
):

    # 로그인한 사용자 확인하기
    user_code = request.session.get("user_code")

    if not user_code:
        return RedirectResponse(
            url='/board/reviews',
            status_code=303
        )
    
    # 신고 대상 게시글 확인하기
    sql_chk = text('''
        SELECT
            board_code
        FROM board_posts
        WHERE board_code = :board_code
    ''')

    report = session.exec(
        sql_chk,
        params={
            'board_code': board_code
        }
    ).mappings().fetchone()

    # 신고 대상 게시글이 없는 경우
    if not report:
        return RedirectResponse(
            url='/board/reviews',
            status_code=303
        )

    # 신고 유형 반환하기
    report_list = {
        '0': '광고·스팸',
        '1': '욕설·비방',
        '2': '부적절한 내용',
        '3': '개인정보 노출',
        '4': '기타'
    }

    # 신고 유형 가져오기
    # report_content이거는 html에서 라디오로 받는 거임
    report_type = report_list.get(report_content, '기타')

    # 신고 유형 + 상세 사유 합치기
    # []+ report_reason을 합치는 코드임 
    final_report_reason = f'[{report_type}] {report_reason.strip()}'

    # 신고 데이터 저장
    sql_report = text('''
        INSERT INTO board_reports(
            report_reason,
            user_code,
            board_code,
            board_report_status
        )
        VALUES(
            :report_reason,
            :user_code,
            :board_code,
            0
        )
    ''')
# 처음에 신고를 보낼 때는 처리 상태 이전이므로 기본 값 0을 보냄
    session.exec(
        sql_report,
        params={
            'report_reason': final_report_reason,
            'user_code': user_code,
            'board_code': board_code
        }
    )

    # DB 저장
    session.commit()

    # 신고 완료 후 게시글 상세 페이지로 이동
    return HTMLResponse(
                content=f'''
                <script>
                    alert('신고처리완료.');
                location.href='/board/reviews/detail/{board_code}'    
                </script>
                '''     
            )
    
# 여행 후기 게시글 수정 라우터입니다.
@router.get("/board/reviews/edit")
def board_review_edit(
    request: Request,
    board_code:int,
    session: Session = Depends(get_session)
    
    ):
    
    print(board_code)
    print('접속했니?')
     
    user_code=request.session.get('user_code')
    
      
    sql = text('''
        select * from board_posts    
        where board_code = :board_code       
    ''')
    
    result = session.exec(sql,params={
        'board_code' : board_code
    }).mappings().fetchone()
    
      #만약에 아니면 튕겨내기
    if not user_code:
        return RedirectResponse(
            url='/board/reviews'
        )
    
    # 여기서 파일 여부 검사
    
    sql_file=text(
        '''
        select * 
        from 
            board_files
        where 
            board_code=:board_code 
        '''
        )
    board_file=session.exec(
        sql_file,
        params={
  
            'board_code':board_code
        }
        ).mappings().fetchall()
        
    return templates.TemplateResponse(
        request=request,
        name="pages/board/review/edit.html",
        context={
            'result': result,
            'board_file':board_file
        }
    )
    
    
# 여행 후기 게시글 수정 후 등록 라우터
@router.post("/board/reviews/edit")
def board_free_ADD(
    request: Request,
    board_code:int= Form(),
    board_title:str = Form(),
    board_content:str = Form(),
    board_file: list[UploadFile] = File(default=[]),
    board_private:int=Form(),
    session: Session = Depends(get_session)

    ):
    user_code=request.session.get('user_code')
        
        #만약에 아니면 튕겨내기
    if not user_code:
            return RedirectResponse(
                url='/board/free'
            )
            
    #해당 글의 제목과 내용을 확인한다
    
    if not board_title.strip() or not board_content.strip():
        return{
            'error':'에러가 발생했습니다'
        }
        
    # 수정할 게시글 조회하기
    try:
        sql_chk=text(
            '''
            select 
                board_code,
                board_content,
                board_title
            from 
                board_posts
            where 
                board_code=:board_code
                
            
            '''
            )
        board=session.exec(
            sql_chk,
            params={
                'board_code':board_code          
            }
        ).mappings().fetchone()
        
        # 게시글 수정하는 sql
        
        sql_update=text('''
                        
        update board_posts
        set 
            board_content=:board_content,
            board_title=:board_title,
            board_private=:board_private
            where board_code=:board_code
            AND user_code=:user_code
                                
        ''')
        
        session.exec(
        sql_update,
        params={
        'board_content':board_content,
        'board_title':board_title,
        'board_private': board_private,
        'board_code':board_code,
        'user_code':user_code,
            
        }  
        )
        
        # 여기에다가 파일 수정 함수 추가
        
        '''
        if문 같은 걸로 파일 첨부 이력이 있는 지
        없는 지만 생각해서 체크하면 될 거같은데 모르겠다..
        
        '''
        
        # 파일이 있으면 지우고 새로 올리지 뭐...
        
        for file in board_file:
            if file.filename:
            
                file_cut=text('''
                    delete from board_files
                    where board_code=:board_code                
                ''')
                session.exec(
                    file_cut,
                    params={
                        'board_code':board_code
                    }
                )

                
            session.commit()
                
                
        
    except Exception as e:
        print("*"*100)
        print("에러가 발생했습니다",e)
        print("*"*100)
        
    return RedirectResponse(
        url=f'/board/reviews/detail/{board_code}',
        status_code=303
    )
    
    
# 여행지 후기 삭제하기-> 원인 발견 경로가 죄다 달랐음
@router.post("/reviews/cut/{board_code}")
def review_cut(
    request: Request,
    board_code: int,
    session: Session = Depends(get_session)
):
    user_code = request.session.get('user_code')

    if not user_code:
        raise HTTPException(
                    status_code=401,
                    detail='로그인이 필요한 서비스입니다.'
                )

    try:
        # 댓글 삭제 (자식 댓글부터 삭제)
        sql_cut_reple = text('''
            DELETE FROM board_comments
            WHERE board_code = :board_code
            AND NOT EXISTS (
                SELECT *
                FROM (
                    SELECT board_parent_comment_code
                    FROM board_comments
                    WHERE board_parent_comment_code IS NOT NULL
                ) AS bpc
                WHERE bpc.board_parent_comment_code =
                    board_comments.board_comment_code
            )
        ''')

        while True:
            result = session.exec(
                sql_cut_reple,
                params={
                    'board_code': board_code
                }
            )

            if result.rowcount == 0:
                break

        # 북마크 삭제
        bookmark_cut = text('''
            DELETE FROM board_bookmarks
            WHERE  board_code = :board_code
        ''')

        cut_result = session.exec(
            bookmark_cut,
            params={
                'board_code': board_code
            }
        )
        #  디버깅용 프린트문 
        # print("삭제된 북마크 개수:", cut_result.rowcount)

        # 3. 추천 / 비추천 이력 삭제
        reaction_cut = text('''
            DELETE FROM board_reactions
            WHERE board_code = :board_code
        ''')

        session.exec(
            reaction_cut,
            params={
                'board_code': board_code
            }
        )
        # 이미지 삭제
        
        img_cut=text(
            '''
            DELETE from board_files
            where board_code=:board_code
            '''
            
        )
        img_cut_result=session.exec(
            img_cut,
            params={
                'board_code':board_code
            }
        )
        print("삭제된 이미지 개수:", img_cut_result.rowcount)
        
        # 신고이력 삭제하기
        
        report_cut=text(
            '''
            DELETE from board_reports
            WHERE board_code = :board_code
           
            '''
        )
        report_cut_result=session.exec(
            report_cut,
            params={
             'board_code': board_code,
             'user_code': user_code   
            }
        )

        # 게시글 삭제
        sql_cut = text('''
            DELETE FROM board_posts
            WHERE board_code = :board_code
            AND user_code = :user_code
        ''')

        result = session.exec(
            sql_cut,
            params={
                'board_code': board_code,
                'user_code': user_code
            }
        )
        print('삭제된 게시 글 수는 몇개일 까요오오옷', result.rowcount)

        if result.rowcount == 0:
            session.rollback()
            print('삭제 실패...')
            return RedirectResponse(
                url='/board/free',
                status_code=303
            )

        # 모든 삭제가 성공했을 때 한 번만 커밋
        session.commit()

        print('게시글 삭제 성공!')

    except Exception as e:
        session.rollback()
        print('게시글 삭제 오류:', e)
        
    return HTMLResponse(
                content=f'''
                <script>
                    alert('게시글 삭제가 완료되었습니다.');
                location.href='/board/reviews'    
                </script>
                '''     
            )



# ==========================================
# 지금은 추천을 누르는 상태
# ==========================================
@router.post('/good')
async def upvote(
    request:Request,
    session: Session = Depends(get_session)  
):
    print('추천 잘되냐?')
    
    
    '''
    특정 타입으로 select 하기보다는 추천이력이 있냐 없냐로
    구현하는게 나을 듯 보여짐
    '''
    
    user_code=request.session.get('user_code')
    
    if not user_code:
        return {
        'result': 'fail',
        'message': '로그인이 필요합니다.'
    }
    
    # board_code를 data에서 뽑아내기
    
    try:
        data= await request.json()
        board_code=data.get('board_code')
        
        # 기존 추천 및 비추천 이력을 확인한다.
        reaction_chk = text(
        '''
        SELECT board_reaction_type
        FROM board_reactions
        WHERE board_code = :board_code
        AND user_code = :user_code
        
        '''
        )
        
        result=session.exec(
            reaction_chk,
            params={
                'user_code':user_code,
                'board_code':board_code
            }
        ).first()
        # 차근 차근 생각해보기.
        # 이랬는데 기존 이력이 있다면?
        # result는 이력이 있는 상태죠
        if result:
            if result.board_reaction_type == 'UP':
                # return {'result': 'fail', 'message': '이미 추천하셨습니다.'}
            
        # 그러면 추천 이력을 지워버림
                board_reaction_update = text(
                    '''
                DELETE FROM board_reactions
                WHERE board_code = :board_code AND user_code = :user_code
                    '''
                )
                session.exec(
                    board_reaction_update,
                    params={
                    'board_code': board_code,
                    'user_code': user_code  
                    }
                )
                
                board_up_down = text(
                    '''
                    UPDATE board_posts
                    SET
                        board_up_count = board_up_count - 1
                    WHERE board_code = :board_code
                    '''
                )
                session.exec(
                    board_up_down,
                    params={
                        'board_code': board_code
                    }
                )
                
                msg='추천을 취소하셨습니다.'
                # 이러면 다른 분기임, 추천을 누르려고 했는데 비추천이였을 경우
                # 그러면 비추천 이력을 지우면 됨 
                
            elif result.board_reaction_type == 'DOWN':
                board_sql=text(
                    '''
                    UPDATE board_reactions
                    SET board_reaction_type = 'UP'
                    WHERE board_code = :board_code AND user_code = :user_code
                    '''
                    )
                session.exec(
                    board_sql,
                    params={
                       'board_code': board_code,
                        'user_code': user_code   
                    }
                )
                
                # 그리고 비추천 수를 줄여버림!
                
                board_down=text(
                    '''
                    UPDATE board_posts
                    SET
                        board_down_count = board_down_count - 1
                    WHERE board_code = :board_code
                    '''
                    )
                session.exec(
                    board_down,
                    params={
                    'board_code': board_code
                    }
                )
                
            # 추천수 증가
                board_count_update = text(
                    '''
                    UPDATE board_posts
                    SET
                        board_up_count = board_up_count + 1
                    WHERE board_code = :board_code
                    '''
                )

                session.exec(
                    board_count_update,
                    params={
                        'board_code': board_code
                    }
                )
                
                msg='추천하셨습니다'
            
        # 기존 이력이 아예 없다면?
        else:
                board_reaction_insert = text(
                '''
                INSERT INTO board_reactions(
                    board_reaction_type,
                    user_code,
                    board_code
                )
                VALUES(
                    'UP',
                    :user_code,
                    :board_code
                )
                '''
            )
                session.exec(
                    board_reaction_insert,
                    params={
                        'user_code': user_code,
                        'board_code': board_code
                    }
                    )
                # 추천수 증가해야지

            
                board_up=text(
                    '''
                    UPDATE board_posts
                    SET board_up_count = board_up_count + 1
                    WHERE board_code = :board_code
                    
                    '''
                    )
            
                session.exec(
                    board_up,
                    params={
                        'board_code': board_code
                    }
                )
                msg='추천'
        session.commit()

        return {'result': 'success', 'message': msg}

    except Exception as e:
        
        session.rollback()
        print("추천 에러:", e)
        return {'result': 'fail', 'message': '추천 처리 중 오류가 발생했습니다.'}

# ==========================================
# 지금은 이제 비추천 제작
# ==========================================   
@router.post('/bad')
async def downvote(
    request:Request,
    session: Session = Depends(get_session)  
):
    print('추천 잘되냐?')
    
    
    '''
    특정 타입으로 select 하기보다는 추천이력이 있냐 없냐로
    구현하는게 나을 듯 보여짐
    '''
    
    user_code=request.session.get('user_code')
    
    if not user_code:
        return {
        'result': 'fail',
        'message': '로그인이 필요합니다.'
    }
    
    # board_code를 data에서 뽑아내기
    # 이미 추천 이력이 있는지 부터 조회함
    try:
        data= await request.json()
        
        board_code=data.get('board_code')
        
        reaction_chk = text(
        '''
        SELECT board_reaction_type
        FROM board_reactions
        WHERE board_code = :board_code
        AND user_code = :user_code
        
        '''
        )
        
        result=session.exec(
            reaction_chk,
            params={
                'user_code':user_code,
                'board_code':board_code
            }
        ).first()
        
        # 이랬는데 기존 이력이 있다면?
        
        # result는 이력이 있는 상태죠
        if result:
            if result.board_reaction_type == 'DOWN':
                # return {'result': 'fail', 'message': '이미 비추천하셨습니다.'}
            
            # 그러면 비추천 이력을 삭제함
                board_reaction_update = text(
                    '''
                    DELETE from board_reactions
                    WHERE board_code = :board_code
                    AND user_code = :user_code
                    '''
                )
                session.exec(
                    board_reaction_update,
                    params={
                    'board_code': board_code,
                    'user_code': user_code  
                    }
                )
            # 비추천을 -1
                board_count_update = text(
                    '''
                    UPDATE board_posts
                    SET
                        board_down_count = board_down_count -1
                    WHERE board_code = :board_code
                    '''
                )

                session.exec(
                    board_count_update,
                    params={
                        'board_code': board_code
                    }
                )
                msg = '비추천 취소'
           
            # 근데 up인 상태면 down으로 바꿈
            elif result.board_reaction_type == 'UP':
                board_sql = text(
                    '''
                    UPDATE board_reactions
                    SET board_reaction_type = 'DOWN'
                    WHERE board_code = :board_code AND user_code = :user_code
                    '''
                )
                session.exec(
                    board_sql,
                    params={
                        'board_code': board_code,
                        'user_code': user_code
                    }
                )

                board_up = text(
                    '''
                    UPDATE board_posts
                    SET
                        board_up_count = board_up_count - 1
                    WHERE board_code = :board_code
                    '''
                )
                session.exec(
                    board_up,
                    params={
                        'board_code': board_code
                    }
                )

                board_count_update = text(
                    '''
                    UPDATE board_posts
                    SET
                        board_down_count = board_down_count + 1
                    WHERE board_code = :board_code
                    '''
                )
                session.exec(
                    board_count_update,
                    params={
                        'board_code': board_code
                    }
                )
                msg = '비 추천 하셨습니다'
                
        # 기존 이력이 없다면?
        else:
                board_reaction_insert = text(
                '''
                INSERT INTO board_reactions(
                    board_reaction_type,
                    user_code,
                    board_code
                )
                VALUES(
                    'DOWN',
                    :user_code,
                    :board_code
                )
                '''
            )
                session.exec(
                    board_reaction_insert,
                    params={
                        'user_code': user_code,
                        'board_code': board_code
                    }
                    )
                # 비추천수 증가해야지

            
                board_up=text(
                    '''
                    UPDATE board_posts
                    SET board_down_count = board_down_count + 1
                    WHERE board_code = :board_code
                    
                    '''
                    )
            
                session.exec(
                    board_up,
                    params={
                        'board_code': board_code
                    }
                )
                msg = '비추천하셨습니다.'

        count_chk = text(
            '''
            SELECT board_up_count, board_down_count
            FROM board_posts
            WHERE board_code = :board_code
            '''
        )
        counts = session.exec(
            count_chk,
            params={'board_code': board_code}
        ).first()

        session.commit()
    
        return {'result': 'success', 'message': msg}
    
    except Exception as e:
        
        session.rollback()
        print("추천 에러:", e)
        return {'result': 'fail', 'message': '추천 처리 중 오류가 발생했습니다.'}



# 여행지 후기 북마크 처리하기
@router.post('/review/bookmark')
def review_bookmark(
    request: Request,
    board_code:int= Form(),
    session: Session = Depends(get_session)
):
    print('user_code:',request.session.get('user_code'))
    user_code=request.session.get('user_code')
    
    if not user_code:
            return HTMLResponse(
            content=f'''
            <script>
                alert('회원만 북마크가 가능합니다.');
            location.href='/board/free/detail/{board_code}'    
            </script>
            '''     
       
        )
            
    # 기존 북마크 이력 조회
    
    bookmark_chk= mark_chk=text(
        '''
        select * 
        from board_bookmarks
        where
            board_code=:board_code
            and user_code=:user_code
        '''
    )
    result=session.exec(
        bookmark_chk,
        params={
            'board_code':board_code,
            'user_code':user_code
        }
    ).first()
    
    # 북마크 이력이 있는거니까 기존 북마크 이력을 지운다
    if result:
        cut_bookmark=text('''
            delete from board_bookmarks
            where user_code=:user_code
            and board_code=:board_code                  
        ''')
        
        session.exec(
            cut_bookmark,
            params={
                'user_code':user_code,
                'board_code':board_code
            }
        )
        session.commit()
        
        return HTMLResponse(
            content=f'''
            <script>
                alert('북마크가 해제되었습니다.');
            location.href='/board/reviews/detail/{board_code}'    
            </script>
            '''     
        )
    
    # 아니면 북마크 안한거니까 값을 넣기
    
    else:
        insert=text(
            '''
            insert into board_bookmarks(
                user_code,board_code
            )
            VALUES(:user_code,:board_code)  
            '''
        )
        
        session.exec(
            insert,params={
                'user_code':user_code,
                'board_code':board_code
            }
        )
        
        session.commit()
        
        return RedirectResponse(
        url=f'/board/reviews/detail/{board_code}',
        status_code=303
        )  
'''

북마크하고서 원래 자리로 돌아온다는 뜻 ㅇㅇ...
'''
#여기에다가 여행지 후기 댓글 지우는 코드 삽입 

"""
여기에 여행지 후기 댓글 지우는 코드를 삽입할 예정입니다.
"""

# @router.post('/reviews/delete')
# def reviews_delete(
#   request: Request,
#     board_code: int = Form(...),
#     board_comment_code: int | None = Form(None),
#     session: Session = Depends(get_session)
# ):
    
#     user_code=request.session.get('user_code')
#      # 로그인 안했으면 걸러주고
#     if user_code is None:
#         raise HTTPException(
#             detail='로그인이 필요합니다',
#             status_code=401
#         )
#          # 대댓글이 있는지 없는지를 췍!
#     try:
#         parent_comment_code_chk = text(
#             '''
#             select * 
#             from board_comments
#             where board_parent_comment_code=:board_comment_code 
#             '''
#         )
#         result = session.exec(
#             parent_comment_code_chk,
#             params={
#                 'board_comment_code': board_comment_code
#             }
#         ).first()

#         # 삭제된 댓글이라고 상태값을 바꾸기 시도
#         if result:
#             sql = text('''
#                 update board_comments
#                 set board_comment_content='삭제된 댓글입니다.'
#                 where board_comment_code=:board_comment_code 
#                 and user_code=:user_code 
#             ''')
#         else:
#             sql = text(
#                 '''
#                 delete from board_comments
#                 where board_comment_code=:board_comment_code
#                 and board_code=:board_code
#                 and user_code=:user_code
#                 '''
#             )

#         result = session.exec(
#             sql,
#             params={
#                 'board_code': board_code,
#                 'board_comment_code': board_comment_code,
#                 'user_code': user_code,
#                 # 'board_parent_comment_code': board_parent_comment_code
#             }
#         )

#         session.commit()

#         # 댓글 삭제하고나서 원래 자리로 이동!
#         return RedirectResponse(
#             url=f'/board/reviews/detail/{board_code}',
#             status_code=303
#         )

#     except Exception as e:
#         session.rollback()
#         print('에러발생 수정 요망', e)
#         return RedirectResponse(
#             url=f'/board/reviews/detail/{board_code}',
#             status_code=303
#         )

        
        



"""

여행 계획명


"""


    
#연결된 여행 계획 보기 라우팅하기
# 이거를 연결하려면 travel_plans 테이블을 select하면 됩니다.
@router.get("/board/reviews/itinerary")
def board_review_itinerary(
    request: Request,
    board_code:Optional[int]=None,
    session: Session = Depends(get_session)
    ):
    # 여기서 찍혀야 되는디
    print('----------------------------------------')
    print('후기로 연결된 여행 일정 잘 들어왔어?')
    print("후기로 연결도니 여행 일정에서 찍힌 보드코드",board_code)
    print("user_code는 찍히냐 근데",request.session.get('user_code'))
    print('@@@@@@@@@@@@@@')
    
    # schedule_code 이거를 찾긴 해야될듯 그리고 board_code를 기반으로
    # plan_code를 찾아 나설거임
    user_code=request.session.get('user_code')
    # 연결된 계획에서 닉네임 띄울 용도로 사용할거임
    
    nickname=text('''
            select u.user_nickname,bp.plan_code from users as u
            join board_posts as bp
            on u.user_code=bp.user_code
            join travel_schedules as ts
            on bp.plan_code=ts.plan_code
            where bp.plan_code=ts.plan_code
            and bp.board_code=:board_code
            
            ''')
    nickname_list=session.exec(
        nickname,
       params={
           'user_code':user_code,
           'board_code' : board_code
       }
    ).mappings().fetchone()
    
    user_nickname=nickname_list['user_nickname']
    
    print('닉네임 찍히니?',user_nickname)

    
    travel_plans=text(
        '''
       select bp.plan_code, tp.plan_title 
        from board_posts bp
        join travel_plans tp 
        on bp.plan_code=tp.plan_code
        join travel_schedules ts
        on ts.plan_code=tp.plan_code
        join travel_plan_history tph
        on tph.plan_code=tp.plan_code
        where bp.board_code=:board_code
        limit 1          
        '''
    )
    
    
    plan_list=session.execute(
        travel_plans,
        {
            'user_code':user_code,
            'board_code' : board_code
        }
    ).mappings().fetchone()
    
    plan_title = plan_list['plan_title']
   
    sql = text('''
        select * from board_posts as bp
        join travel_plans as tp
        on bp.plan_code = tp.plan_code
        join travel_schedules as ts
        on tp.plan_code = ts.plan_code
        join travel_places as tpa
        on ts.place_code = tpa.place_code
        where bp.board_type='REVIEW'
        and tp.plan_code = :plan_code
        order by ts.schedule_day asc, ts.schedule_order asc
    ''')

    result = session.execute(sql,{
        'plan_code' : plan_list['plan_code']
    }).mappings().fetchall()

    print(result)
    
    start_date = result[0]['schedule_start_time'].strftime('%Y-%m-%d')
    end_date = result[-1]['schedule_end_time'].strftime('%m-%d')

    temp = {}

    for re in result :
        day = re['schedule_day']
        order = re['schedule_order']

        if day not in temp :
            temp[day] = {}

        temp[day][order] =  dict(re)

    # Jinja로 사용해보기
    for day, schedules in temp.items() :
        print(day, ' 일차')

        for order, schedule in schedules.items() :
            print(f'{day} 일차 중 {order} 번 째 계획')
            print(f'에 대한 장소 명 : {schedule['place_title']}')

    
    #그러면 이제 꺼내서 사용을 해야되고 fetchone써도됨
    
    #여행 일차의 몇 번쨰,
    
    # 여행일 날짜, 방문예정,이동시간은 미정,그리고 여행일차
    # plan_title=plan_list[0]['plan_title'] #계획명 
    # schedule_start_time=plan_list[0]['schedule_start_time'] # 시작
    # schedule_end_time=plan_list[0]['schedule_end_time']#종료
    # schedule_day=plan_list[0]['schedule_day']#여행 일차
    # schedule_title=plan_list[0]['schedule_title']# 일정 제목
    # schedule_order=plan_list[0]['schedule_order'] # 여행 일차의 몇번 째인지 알려줌
   
   
    # print('근데 어떤 유저가 간거여',user_code) 
    # print(plan_title)
    # print(schedule_start_time)
    # print(schedule_end_time)
    
    # print('---------------------------')
    # print(schedule_day)
    # print(schedule_order)
    # print('---------------------------')
    # print(schedule_title)
    
    # 여행 계획명

   
    
    # # 여행 계획 완료 여부도 같이 뽑기
    # plan_detail_complete = plan_list[0]['plan_is_completed']
    
    print('-'*30)
    # print(plan_title)
    # print(plan_detail_start_time)
    # print(plan_detail_end_time)
    # print(plan_detail_complete)
    return templates.TemplateResponse(
        request=request,
        context={
            'user_code':user_code,
            'plan_list':plan_list,
            'board_code':board_code,
            'plan_title':plan_title,
            'temp' : temp,
            'start_date' : start_date,
            'end_date' : end_date,
            'nickname_list':nickname_list,
            'user_nickname':user_nickname
            
        },
        name="pages/board/review/itinerary.html"
       
    )


   
    

    

# ==========================================
# 하단에 여행 계획 공유 코드 삽입-리스트를 뿌려준다.
# ==========================================      
        
# 여행 계획 공유 게시판 라우팅 작업까지만 수행하는걸로 이거하면 
# 여행 계획 공유에서 나온 리스트가 쭉~나온다
@router.get("/board/plans")
def board_plans_list(
    request: Request, 
    plan_search: str = '', # 이거는 검색할 때 쓸것.
    plan_sort:str='newest', # 정렬을 하려고 노력중
    page: int = 1,
    session: Session = Depends(get_session)
):

    print("여행후기 접속 정상이니?")
    print("전달받은 정렬값:", plan_sort)
    print('@'*30)
    plan_search = plan_search.strip()  # 혹시 모를 공백 제거
    """
    페이징은 추후에 수정 예정입니다
    """
   

    # 정렬 방식
    # 만들어두고 가져다 쓰자 ㄱㄱ
    order_by=''
    if plan_sort=='newest': # 최신순
        order_by=' board_created_at DESC'
    elif plan_sort=='oldest': # 오래된 순 
        order_by=' board_created_at ASC'
    elif plan_sort=='recommend': # 추천순 
        order_by=' board_up_count DESC'
    elif plan_sort=='lookup': # 조회수 
                order_by='board_view_count DESC'
                
                
    
    # 페이지가 1보다 작으면 1로 설정
    if page < 1:
        page = 1

    # 한 페이지당 게시글은 10개로 설정
    page_size = 10
    page_start = (page - 1) * page_size
    # 검색 조건에 맞는 sql문을 작성한다
    
    # 검색용 파라미터들 모음집
    params={
        'plan_search': plan_search,
        'search_keyword': '%' + plan_search + '%',
        'page_start':page_start,
        'page_size':page_size  
    }
    
    
    # 여행 계획 게시글을 조회한닷
    sql=text(f'''
        SELECT *
        FROM board_posts AS bp
        JOIN users AS u
        ON bp.user_code = u.user_code
        WHERE (bp.board_type = "PLAN")
        AND (bp.plan_code is not null)
        AND (bp.board_private=0)
        AND (
            :plan_search = ''
            OR (
                bp.board_title LIKE :search_keyword
                OR bp.board_content LIKE :search_keyword
            )
        )
      
        
        ORDER BY {order_by}
        
        LIMIT :page_start, :page_size
        
                       
      ''')
    result=session.execute(sql,params)
    
    plan_list=result.mappings().fetchall()
    
    # 이제는 검색 조건에 맞는 전체 게시글 수를 센다
    
    sql_count=text(
        f'''
        SELECT COUNT(board_code) AS board_plan_count
        FROM board_posts AS bp
        JOIN users AS u
        ON bp.user_code = u.user_code
        WHERE (bp.board_type = "PLAN")
        AND (bp.plan_code is not null)
        AND (bp.board_private=0)
        AND (
            :plan_search = ''
            OR (
                bp.board_title LIKE :search_keyword
                OR bp.board_content LIKE :search_keyword
            )
        ) 
    
        '''
        
    )
    plan_count=session.execute(
        sql_count,
        params
     
    ).scalar_one() #첫 번째 값을 꺼내 반환한다는 뜻
    
    # 전체 페이지 수 계산
    total_page = (plan_count + page_size - 1) // page_size
    
    print("정렬값:", repr(plan_sort))
    print("HTML 전달 직전:", repr(plan_sort)) 

   
    return templates.TemplateResponse(
        request=request,
        name="pages/board/plan/list.html",
        context={
            'plan_list': plan_list,
            'plan_search': plan_search,
            'page': page,
            'total_page': total_page,
            'plan_sort':plan_sort             
        }
    )
    
# 여행 계획 공유에 달린 댓글 제거하는 로직입니다.
@router.post('/plan/comment/cut')
def comment_cutcutcut(
   request: Request,
    board_code: int = Form(...),
    board_comment_code: int | None = Form(None),
    session: Session = Depends(get_session)
):
    user_code = request.session.get('user_code')
    
     # 로그인 안했으면 걸러주고
    if user_code is None:
        raise HTTPException(
            detail='로그인이 필요합니다',
            status_code=401
        )
        
     # 대댓글 여부 검사
    try:
        parent_comment_code_chk = text(
            '''
            select * 
            from board_comments
            where board_parent_comment_code=:board_comment_code 
            '''
        )
        result = session.exec(
            parent_comment_code_chk,
            params={
                'board_comment_code': board_comment_code
            }
        ).first()

        # 삭제된 댓글이라고 상태값을 바꿔치기 함
        if result:
            sql = text('''
                update board_comments
                set board_comment_content='삭제된 댓글입니다.'
                where board_comment_code=:board_comment_code 
                and user_code=:user_code 
            ''')
        else:
            sql = text(
                '''
                delete from board_comments
                where board_comment_code=:board_comment_code
                and board_code=:board_code
                and user_code=:user_code
                '''
            )

        result = session.exec(
            sql,
            params={
                'board_code': board_code,
                'board_comment_code': board_comment_code,
                'user_code': user_code,
                
            }
        )

        session.commit()
    # 댓글 삭제하고 나서 원래 자리로 이동함
    
        return RedirectResponse(
                url=f'/board/plans/detail/{board_code}',
                status_code=303
            )
    except Exception as e:
        session.rollback()
        print('에러발생 수정 요망', e)
        return RedirectResponse(
            url=f'/board/plans/detail/{board_code}',
            status_code=303
        )

# 여행 계획 공유 상세 라우터 path경로 써야함

@router.get('/board/plans/detail/{board_code}')
def board_plans_detail(
    request: Request,
    board_code:int,
    session: Session = Depends(get_session)
    ):
    print("잘 접속되었는지?")
    
    user_code=request.session.get('user_code')
    
    if not user_code:
        RedirectResponse(
            url='/board/plans',
            status_code=303
        )
    
     # 게시글까지 조회하는 코드    
    sql=text('''
            SELECT 
            b.board_code,
            b.board_title,
            u.user_code,      
            u.user_nickname,
            b.board_content ,
            b.board_up_count,
            b.board_down_count,
            b.board_private,
            b.board_type,
            b.board_view_count,
            b.board_updated_at,
            b.board_created_at,
            b.plan_code
           
            FROM board_posts b
            JOIN users u ON b.user_code = u.user_code
            where b.board_code=:board_code
            and b.board_type="PLAN"         
             ''')
    board=session.execute(
        sql,{
            'board_code':board_code
        }
    ).mappings().first()
    
    if not board:
        return RedirectResponse(
            url='/board/plans',
            status_code=303
        )
    
    print(board)
    
    # 파일 조회하는 부분
    file_sql=text(
        '''
        select *
        from board_files
        where board_code=:board_code
        '''
        )
    
    board_file=session.exec(
        file_sql,
        params={
            
            'board_code':board_code
        }
    ).mappings().fetchall()
    
    
    # 북마크 이력 조회
    
    bookmark=text('''
            select * from board_bookmarks
            where user_code=:user_code
            and board_code=:board_code       
                  
            ''')
    result=None
    
    if user_code:
        result=session.exec(
            bookmark,
            params={
                'user_code':user_code,
                'board_code':board_code
                
            }
        ).mappings().first()
    
    if result:
        print('bookmark있구만')
    else:
        print('북마크 이력 미존재') 
    
    # 댓글 및 대댓글 재귀조회
    
    reple_sql=text('''
                   
        with recursive comment_recu AS(
            select 
                bc.board_comment_code,
                bc.board_comment_content,
                bc.board_parent_comment_code,	
                bc.user_code,
                u.user_nickname,
                bc.board_code,
                1 as level,
                cast(bc.board_comment_code as char(1000)) as sort_key
                
            from board_comments bc 
            join users u  using(user_code )
            where (bc.board_parent_comment_code is null) 
            AND bc.board_code=:board_code
            
            union all
            select 
                
                bc.board_comment_code,
                bc.board_comment_content,
                bc.board_parent_comment_code,
                
                bc.user_code,
                u.user_nickname,
                bc.board_code,
                
                cr.level +1 as level,
                
                concat(
                cr.sort_key,
                '-',
                bc.board_comment_code
                ) as sort_key
                
                from board_comments bc
                join comment_recu cr
                on bc.board_parent_comment_code=cr.board_comment_code
                join users u 
                on bc.user_code =u.user_code 
            )

            select * 
            from comment_recu
            order  by sort_key;           
                            
                    
    ''')
    
    reple_list=session.execute(
        reple_sql,
        {'board_code':board_code}
    ).mappings().fetchall()
    
    #  조회수 증가
        
    view_count_up=text(
            '''
            update board_posts
            set board_view_count=board_view_count+1
            where board_code=:board_code
            
            '''
            
        )
    
    session.exec(
        view_count_up,
        params={'board_code':board_code}
    )
    session.commit()
    
    # 대댓글 목록도 담아서 보여줘야함
    return templates.TemplateResponse(
        request=request,
        context={
            'board':board,
            'reple_list':reple_list,
            'bookmark': bool(result),
            'board_file':board_file
            }, 
        name="pages/board/plan/detail.html"
        )
# 댓글 작성 및 대댓글 
@router.post('/plan/comment/{board_code}') 
def plan_board_comment(
   request: Request,
   board_code:int,
   board_comment_content:str=Form(),
   board_parent_comment_code:int | None = Form(None),
   session: Session = Depends(get_session)
):
    
    user_code=request.session.get('user_code')
    
    # 대댓글인 경우 부모댓글 확인 절차
    
    if board_parent_comment_code is not None:
        parent_comment_code=text('''
        
        select board_comment_code
        from board_comments
        where board_comment_code=:board_comment_code
        and board_code=:board_code 
        ''')
    # 해당 게시물에 대한 댓글인지 확인한다.
    
        parent=session.exec(
        parent_comment_code,
        params={
            'board_comment_code':board_parent_comment_code,
            'board_code':board_code
            
        }
        
        )
    
        if not parent:
            print('에러에러에러에러 코딩코딩코딩코딩')
        
    sql=text('''
             
        insert into board_comments(
            board_comment_content,
            board_parent_comment_code,
            board_code,
            user_code
        )
        VALUES(
        :board_comment_content,
        :board_parent_comment_code,
        :board_code,
        :user_code 
        )          
             ''') 
    
    session.exec(
        sql,
        params={
        'board_comment_content':board_comment_content,
        'board_parent_comment_code':board_parent_comment_code,
        'board_code':board_code,
        'user_code':user_code    
        }
    )
    
    session.commit()
    # 댓글 등록후 다시 해당게시글로 이동
    return RedirectResponse(
        url=f'/board/plans/detail/{board_code}',
        status_code=303
    )  
    
"""
여행 계획 공유 북마크 
"""
@router.post('/plans/bookmark')
def plan_bookmark(
    request: Request,
    board_code:int= Form(),
    session: Session = Depends(get_session)
):
    print('boare_code:',board_code)
    print('user_code:',request.session.get('user_code'))
    user_code=request.session.get('user_code')
    
    if not user_code:
            return HTMLResponse(
            content=f'''
            <script>
                alert('회원만 북마크가 가능합니다.');
            location.href='/board/plans/detail/{board_code}'    
            </script>
            '''     
       
        )
    # 기존 북마크 이력 조회하기
    
    mark_chk=text(
        '''
        select * 
        from board_bookmarks
        where
            board_code=:board_code
            and user_code=:user_code
        '''
    )
    result=session.exec(
        mark_chk,
        params={
            'board_code':board_code,
            'user_code':user_code
        }
    ).first()
    
    if result:
        #  기존 북마크 이력 삭제
        cut_bookmark=text('''
            delete from board_bookmarks
            where user_code=:user_code
            and board_code=:board_code                  
        ''')
        
        session.exec(
            cut_bookmark,
            params={
                'user_code':user_code,
                'board_code':board_code
            }
        )
        session.commit()
        
        return RedirectResponse(
            url=f'/board/plans/detail/{board_code}',
            status_code=303
        )
    else:
        # 북마크 안했는지 확인 했으니까 값을 넣으면 됨
        
        insert=text(
            '''
            insert into board_bookmarks(
                user_code,board_code
            )
            VALUES(:user_code,:board_code)  
            '''
        )
        
        session.exec(
            insert,params={
                'user_code':user_code,
                'board_code':board_code
            }
        )
        # DB에 저장
        session.commit()
        
        return RedirectResponse(
        url=f'/board/plans/detail/{board_code}',
        status_code=303
        )  
# 추천 비추천 시스템 가동

@router.post('/recommend')
async def upvote(
    request:Request,
    session: Session = Depends(get_session)  
):
    print('추천 잘되냐?')
    
    
    '''
    특정 타입으로 select 하기보다는 추천이력이 있냐 없냐로
    구현하는게 나을 듯 보여짐
    '''
    
    user_code=request.session.get('user_code')
    
    if not user_code:
        return {
        'result': 'fail',
        'message': '로그인이 필요합니다.'
    }
    
    # board_code를 data에서 뽑아내기
    
    try:
        data= await request.json()
        board_code=data.get('board_code')
        
        # 기존 추천 및 비추천 이력을 확인한다.
        reaction_chk = text(
        '''
        SELECT board_reaction_type
        FROM board_reactions
        WHERE board_code = :board_code
        AND user_code = :user_code
        
        '''
        )
        
        result=session.exec(
            reaction_chk,
            params={
                'user_code':user_code,
                'board_code':board_code
            }
        ).first()
        # 차근 차근 생각해보기.
        # 이랬는데 기존 이력이 있다면?
        # result는 이력이 있는 상태죠
        if result:
            if result.board_reaction_type == 'UP':
                # return {'result': 'fail', 'message': '이미 추천하셨습니다.'}
            
        # 그러면 추천 이력을 지워버림
                board_reaction_update = text(
                    '''
                DELETE FROM board_reactions
                WHERE board_code = :board_code AND user_code = :user_code
                    '''
                )
                session.exec(
                    board_reaction_update,
                    params={
                    'board_code': board_code,
                    'user_code': user_code  
                    }
                )
                
                board_up_down = text(
                    '''
                    UPDATE board_posts
                    SET
                        board_up_count = board_up_count - 1
                    WHERE board_code = :board_code
                    '''
                )
                session.exec(
                    board_up_down,
                    params={
                        'board_code': board_code
                    }
                )
                
                msg='추천 취소'
                # 이러면 다른 분기임, 추천을 누르려고 했는데 비추천이였을 경우
                # 그러면 비추천 이력을 지우면 됨 
                
            elif result.board_reaction_type == 'DOWN':
                board_sql=text(
                    '''
                    UPDATE board_reactions
                    SET board_reaction_type = 'UP'
                    WHERE board_code = :board_code AND user_code = :user_code
                    '''
                    )
                session.exec(
                    board_sql,
                    params={
                       'board_code': board_code,
                        'user_code': user_code   
                    }
                )
                
                # 그리고 비추천 수를 줄여버림!
                
                board_down=text(
                    '''
                    UPDATE board_posts
                    SET
                        board_down_count = board_down_count - 1
                    WHERE board_code = :board_code
                    '''
                    )
                session.exec(
                    board_down,
                    params={
                    'board_code': board_code
                    }
                )
                
            # 추천수 증가
                board_count_update = text(
                    '''
                    UPDATE board_posts
                    SET
                        board_up_count = board_up_count + 1
                    WHERE board_code = :board_code
                    '''
                )

                session.exec(
                    board_count_update,
                    params={
                        'board_code': board_code
                    }
                )
                
                msg='추천하셨습니다'
            
        # 기존 이력이 아예 없다면?
        else:
                board_reaction_insert = text(
                '''
                INSERT INTO board_reactions(
                    board_reaction_type,
                    user_code,
                    board_code
                )
                VALUES(
                    'UP',
                    :user_code,
                    :board_code
                )
                '''
            )
                session.exec(
                    board_reaction_insert,
                    params={
                        'user_code': user_code,
                        'board_code': board_code
                    }
                    )
                # 추천수 증가해야지

            
                board_up=text(
                    '''
                    UPDATE board_posts
                    SET board_up_count = board_up_count + 1
                    WHERE board_code = :board_code
                    
                    '''
                    )
            
                session.exec(
                    board_up,
                    params={
                        'board_code': board_code
                    }
                )
                msg='추천'
        session.commit()

        return {'result': 'success', 'message': msg}

    except Exception as e:
        
        session.rollback()
        print("추천 에러:", e)
        return {'result': 'fail', 'message': '추천 처리 중 오류가 발생했습니다.'} 

# 비추천 


@router.post('/ncoment')
async def downvote(
    request:Request,
    session: Session = Depends(get_session)  
):
    print('추천 잘되냐?')
    
    
    '''
    특정 타입으로 select 하기보다는 추천이력이 있냐 없냐로
    구현하는게 나을 듯 보여짐
    '''
    
    user_code=request.session.get('user_code')
    
    if not user_code:
        return {
        'result': 'fail',
        'message': '로그인이 필요합니다.'
    }
    
    # board_code를 data에서 뽑아내기
    # 이미 추천 이력이 있는지 부터 조회함
    try:
        data= await request.json()
        
        board_code=data.get('board_code')
        
        reaction_chk = text(
        '''
        SELECT board_reaction_type
        FROM board_reactions
        WHERE board_code = :board_code
        AND user_code = :user_code
        
        '''
        )
        
        result=session.exec(
            reaction_chk,
            params={
                'user_code':user_code,
                'board_code':board_code
            }
        ).first()
        
        # 이랬는데 기존 이력이 있다면?
        
        # result는 이력이 있는 상태죠
        if result:
            if result.board_reaction_type == 'DOWN':
                # return {'result': 'fail', 'message': '이미 비추천하셨습니다.'}
            
            # 그러면 비추천 이력을 삭제함
                board_reaction_update = text(
                    '''
                    DELETE from board_reactions
                    WHERE board_code = :board_code
                    AND user_code = :user_code
                    '''
                )
                session.exec(
                    board_reaction_update,
                    params={
                    'board_code': board_code,
                    'user_code': user_code  
                    }
                )
            # 비추천을 -1
                board_count_update = text(
                    '''
                    UPDATE board_posts
                    SET
                        board_down_count = board_down_count -1
                    WHERE board_code = :board_code
                    '''
                )

                session.exec(
                    board_count_update,
                    params={
                        'board_code': board_code
                    }
                )
                msg = '비추천 취소'
           
            # 근데 up인 상태면 down으로 바꿈
            elif result.board_reaction_type == 'UP':
                board_sql = text(
                    '''
                    UPDATE board_reactions
                    SET board_reaction_type = 'DOWN'
                    WHERE board_code = :board_code AND user_code = :user_code
                    '''
                )
                session.exec(
                    board_sql,
                    params={
                        'board_code': board_code,
                        'user_code': user_code
                    }
                )

                board_up = text(
                    '''
                    UPDATE board_posts
                    SET
                        board_up_count = board_up_count - 1
                    WHERE board_code = :board_code
                    '''
                )
                session.exec(
                    board_up,
                    params={
                        'board_code': board_code
                    }
                )

                board_count_update = text(
                    '''
                    UPDATE board_posts
                    SET
                        board_down_count = board_down_count + 1
                    WHERE board_code = :board_code
                    '''
                )
                session.exec(
                    board_count_update,
                    params={
                        'board_code': board_code
                    }
                )
                msg = '비 추천 하셨습니다'
                
        # 기존 이력이 없다면?
        else:
                board_reaction_insert = text(
                '''
                INSERT INTO board_reactions(
                    board_reaction_type,
                    user_code,
                    board_code
                )
                VALUES(
                    'DOWN',
                    :user_code,
                    :board_code
                )
                '''
            )
                session.exec(
                    board_reaction_insert,
                    params={
                        'user_code': user_code,
                        'board_code': board_code
                    }
                    )
                # 비추천수 증가해야지

            
                board_up=text(
                    '''
                    UPDATE board_posts
                    SET board_down_count = board_down_count + 1
                    WHERE board_code = :board_code
                    
                    '''
                    )
            
                session.exec(
                    board_up,
                    params={
                        'board_code': board_code
                    }
                )
                msg = '비추천하셨습니다.'

        count_chk = text(
            '''
            SELECT board_up_count, board_down_count
            FROM board_posts
            WHERE board_code = :board_code
            '''
        )
        counts = session.exec(
            count_chk,
            params={'board_code': board_code}
        ).first()

        session.commit()
    
        return {'result': 'success', 'message': msg}
    
    except Exception as e:
        
        session.rollback()
        print("추천 에러:", e)
        return {'result': 'fail', 'message': '추천 처리 중 오류가 발생했습니다.'} 
    
    
#여행지에 연결된 여행 계획보기를 더 먼저해야함 


from config import KAKAO_MAP_API_KEY
map_app_key = KAKAO_MAP_API_KEY
# 그러면 여기에다가 plan_code를 묻히면 됨
@router.get("/board/plans/itinerary")
def board_plan_itinerary(
    request: Request,
    board_code:Optional[int]=None,
    session: Session = Depends(get_session)
    ):
    # 여기서 찍혀야 되는디
    print('----------------------------------------')
    print('후기로 연결된 여행 일정 잘 들어왔어?')
    print("후기로 연결도니 여행 일정에서 찍힌 보드코드",board_code)
    print("user_code는 찍히냐 근데",request.session.get('user_code'))
    print('@@@@@@@@@@@@@@')
    
    # schedule_code 이거를 찾긴 해야될듯 그리고 board_code를 기반으로
    # plan_code를 찾아 나설거임
    user_code=request.session.get('user_code')
    
    
    nickname=text('''
            select u.user_nickname,bp.plan_code from users as u
            join board_posts as bp
            on u.user_code=bp.user_code
            join travel_schedules as ts
            on bp.plan_code=ts.plan_code
            where bp.plan_code=ts.plan_code
            and bp.board_code=:board_code
            
            ''')
    nickname_list=session.exec(
       nickname,
       params={
           'user_code':user_code,
           'board_code' : board_code
       }
    ).mappings().fetchone()
    user_nickname=nickname_list['user_nickname']
    
    print('닉네임 찍히니?',user_nickname)
    
    travel_plans=text(
        '''
       select bp.plan_code, tp.plan_title 
        from board_posts bp
        join travel_plans tp 
        on bp.plan_code=tp.plan_code
        join travel_schedules ts
        on ts.plan_code=tp.plan_code
        join travel_plan_history tph
        on tph.plan_code=tp.plan_code
        where bp.board_code=:board_code
        limit 1          
        '''
    )
    
    plan_list=session.execute(
        travel_plans,
        {
            'user_code':user_code,
            'board_code' : board_code
        }
    ).mappings().fetchone()
    
    plan_title = plan_list['plan_title']
    # reviews/itinerary와 다른점은 board_type이 plan이라는 것뿐
    sql = text('''
        select * from board_posts as bp
        join travel_plans as tp
        on bp.plan_code = tp.plan_code
        join travel_schedules as ts
        on tp.plan_code = ts.plan_code
        join travel_places as tpa
        on ts.place_code = tpa.place_code
        where bp.board_type='plan'
        and tp.plan_code = :plan_code
        order by ts.schedule_day asc, ts.schedule_order asc
    ''')

    result = session.execute(sql,{
        'plan_code' : plan_list['plan_code']
    }).mappings().fetchall()
    

    print(result)
    
    start_date = result[0]['schedule_start_time'].strftime('%Y-%m-%d')
    end_date = result[-1]['schedule_end_time'].strftime('%m-%d')
    

    temp = {}

    for re in result :
        day = re['schedule_day']
        order = re['schedule_order']

        if day not in temp :
            temp[day] = {}

        temp[day][order] =  dict(re)

    # Jinja로 사용해보기
    for day, schedules in temp.items() :
        print(day, ' 일차')

        for order, schedule in schedules.items() :
            print(f'{day} 일차 중 {order} 번 째 계획')
            print(f'에 대한 장소 명 : {schedule['place_title']}')

    
    print('-'*30)
    print(plan_title)
    # print(plan_detail_start_time)
    # print(plan_detail_end_time)
    # print(plan_detail_complete)
    return templates.TemplateResponse(
        request=request,
        context={
            'user_code':user_code,
            'plan_list':plan_list,
            'board_code':board_code,
            'plan_title':plan_title,
            'temp' : temp,
            'start_date' : start_date,
            'end_date' : end_date,
            'user_nickname':user_nickname,
            'nickname_list':nickname_list,
            'kakao_map_app_key':map_app_key
            
        },
        name="pages/board/plan/itinerary.html"
       
    )




# #여행 계획 게시판 신고  
# @router.get("/board/reviews/detail/report")
# def board_review_detail_report(request: Request):
#     return templates.TemplateResponse(request=request, name="pages/board/review/detail_report.html")
    





@router.get("/board/plans/edit/{board_code}")
def board_plan_edit(
    request: Request,
    board_code: Optional[int] = None,
    session: Session = Depends(get_session)
):

    user_code = request.session.get('user_code')

    if not user_code:
        return RedirectResponse(
            url='/board/plans',
            status_code=303
        )

    # 게시글 및 여행 계획 조회
    sql = text('''
        select *
        from board_posts as bp
        join travel_plans as tp
        on bp.plan_code = tp.plan_code
        join travel_schedules as ts
        on tp.plan_code = ts.plan_code
        join travel_places as tpa
        on ts.place_code = tpa.place_code
        where bp.board_type = 'PLAN'
        and bp.board_code = :board_code
        and bp.user_code = :user_code
        order by ts.schedule_day asc, ts.schedule_order asc
    ''')

    result = session.execute(
        sql,
        {
            'board_code': board_code,
            'user_code': user_code
        }
    ).mappings().fetchall()

    temp = {}

    '''
    temp = {
        day: {
            order: {
                여행 일정 정보
            }
        }
    }
    '''

    for re in result:

        day = re['schedule_day']
        order = re['schedule_order']

        if day not in temp:
            temp[day] = {}

        temp[day][order] = dict(re)

    # 게시글 정보
    board = dict(result[0]) if result else None

    return templates.TemplateResponse(
        request=request,
        name="pages/board/plan/edit.html",
        context={
            'result': board,
            'schedule': temp
        }
    )



#######################
#######################
# 공유글 북마크하는 거 구분선으로 그어둠

"""
조회를 해보니까 북마크는 들어갔다



"""


# 공유글 북마크 하기!

@router.post('/plan/bookmark')
async def plans_bookmark(
    request:Request,
    session:Session=Depends(get_session)
):
    print("북마크 되긴하니?")
    
    user_code=request.session.get('user_code')
    
    # 로그인 여부 검사
    
    if not user_code:
        return RedirectResponse(
        url='/auth/login',
        status_code=303
    )
    
    try:
        data=await request.json()
        board_code=data.get('board_code')
        
        # 기존 북마크 이력을 확인한다
        
        bookmark_chk=text('''
        
        select * 
        from board_bookmarks
        where 
            board_code=:board_code
            and user_code=:user_code            
        ''')
        result=session.exec(
            bookmark_chk,
            params={
            'board_code':board_code,
            'user_code':user_code  
            }
        ).first()
        
        # 만약에 북마크가 있으면 기존 북마크 이력을 제거
        if result:
            cut_bookmark=text('''
            delete from board_bookmarks
            where user_code=:user_code
            and board_code=:board_code                  
        ''')
        
            session.exec(
                cut_bookmark,
                params={
                    'user_code':user_code,
                    'board_code':board_code
                }
            )
            session.commit()
        else:
            insert=text(
            '''
            insert into board_bookmarks(
                user_code,board_code
            )
            VALUES(:user_code,:board_code)  
            '''
        )
    
            session.exec(
                insert,params={
                    'user_code':user_code,
                    'board_code':board_code
                }
            )
            
            session.commit()
            
        return {"result": "success"}
            
    except Exception as e:
        session.rollback()
        print("에러 발생 ",e)
        return {"result": "fail"}


 # /board/reviews/itinerary 여기서 넘어가는 북마크... 
 
 
 
@router.post('/reviews/bookmark')
async def reviews_bookmark(
    request:Request,
    session:Session=Depends(get_session)
):
    print("북마크 되긴하니?")
    
    user_code=request.session.get('user_code')
    
    # 로그인 여부 검사
    
    if not user_code:
        return RedirectResponse(
        url='/auth/login',
        status_code=303
    )
    
    try:
        data=await request.json()
        board_code=data.get('board_code')
        
        # 기존 북마크 이력을 확인한다
        
        bookmark_chk=text('''
        
        select * 
        from board_bookmarks
        where 
            board_code=:board_code
            and user_code=:user_code            
        ''')
        result=session.exec(
            bookmark_chk,
            params={
            'board_code':board_code,
            'user_code':user_code  
            }
        ).first()
        
        # 만약에 북마크가 있으면 기존 북마크 이력을 제거
        if result:
            cut_bookmark=text('''
            delete from board_bookmarks
            where user_code=:user_code
            and board_code=:board_code                  
        ''')
        
            session.exec(
                cut_bookmark,
                params={
                    'user_code':user_code,
                    'board_code':board_code
                }
            )
            session.commit()
        else:
            insert=text(
            '''
            insert into board_bookmarks(
                user_code,board_code
            )
            VALUES(:user_code,:board_code)  
            '''
        )
    
            session.exec(
                insert,params={
                    'user_code':user_code,
                    'board_code':board_code
                }
            )
            
            session.commit()
            
        return {"result": "success"}
            
    except Exception as e:
        session.rollback()
        print("에러 발생 ",e)
        return {"result": "fail"}
 
# 여행 후기작성에서 임시 작성 불러오기 


    
# ==========================================
# 임시저장등록(항목이 있을 떄인데 불러오는게 없는 상태인거임 )
# ==========================================
@router.post('/reviews/draft/get')
async def board_reviews_draft_get(
    request:Request,
    session: Session = Depends(get_session)
):
    data = await request.json()
    # print('data : ', data)
    draft_code = data.get('board_draft_code', '')
    
    sql = text('''
        select * 
        from board_drafts
        where board_draft_code = :draft_code           
    ''')
    
    result = session.exec(
        sql, 
        params={
        'draft_code' : draft_code
    }).mappings().fetchone()
    
    return {
        'result' : result
    }
 

# 여행 계획작성...
# plan코드 넘겨 받아서 하는 것으로 하고
# 임시저장같은거 패스하고 그냥 글작성하는 것처럼 바로 만들어야징
@router.get("/board/plans/write")
def board_plan_write(
    request:Request,
    plan_code:Optional[int]=None,
    board_draft_code:Optional[int]=None, #임시저장 글이 있을 수도있음
    session: Session = Depends(get_session)
):
    print("여행 후기 작성화면 잘 들어왔니??")
    
    user_code=request.session.get('user_code')
    
    
    # 여행 후기 게시판에 임시작성 글이 있었는 지 체크함
    
    draft_chk=text(
        '''
        select
             board_draft_code,
             board_draft_title,
             board_draft_content,
             board_draft_private
        from board_drafts
        WHERE 
                user_code = :user_code
                AND board_type = 'plan'
        order by board_draft_created_at 
             
        LIMIT 5
        '''
        )
    result=session.exec(
        draft_chk,
        params={
           'user_code':user_code,
            'board_draft_code':board_draft_code
        }
    ).mappings().fetchall()
    
    # travel_plans여기서 여행 완료된걸 select해서 보여주면 될듯
    
    travel_plans=text(
        '''
        select * 
        from travel_plans
        where user_code=:user_code
        and plan_is_completed=1
        '''
    )
    completed=session.execute(
        travel_plans,
        {
          'user_code':user_code,
          'plan_code': plan_code 
        }
    ).mappings().fetchall()
    
    travel_plans_detail = text('''
        select * 
        from travel_plans as tp
        join travel_plan_history as tph
        on tp.plan_code = tph.plan_code
        join travel_schedules as ts
        on tp.plan_code = ts.plan_code
        where tp.plan_code = :plan_code            
    ''')
    
    plans_detail = session.execute(travel_plans_detail,{
        'plan_code' : plan_code
    }).mappings().fetchall()
    
    plan_detail_title = plans_detail[0]['plan_title']
    plan_detail_complete = plans_detail[0]['plan_is_completed']
    plan_detail_start_time = plans_detail[0]['schedule_start_time'].strftime("%Y.%m.%d")
    plan_detail_end_time = plans_detail[-1]['schedule_end_time'].strftime("%m.%d")
    
    print('-'*30)
    print(plan_detail_title)
    print(plan_detail_complete)
    print(plan_detail_start_time)
    print(plan_detail_end_time)

    return templates.TemplateResponse(request=request, 
            name="pages/board/plan/write.html",
            context={
               'user_id': request.session.get('user_id'),
               'result':result,
               'completed':completed,
               'plan_code':plan_code,
               'plan_detail_title' : plan_detail_title,
               'plan_detail_complete' : plan_detail_complete,
               'plan_detail_start_time' : plan_detail_start_time,
               'plan_detail_end_time' : plan_detail_end_time
               
            }
         )
#여행 계획 공유하기
# 라우팅도 안했다 아오


# 수정


@router.post("/board/plans/edit")
def plans_edit(
    request: Request,
    board_code: int = Form(),
    board_title: str = Form(),
    board_content: str = Form(),
    board_private: int = Form(),
    session: Session = Depends(get_session)
):

    user_code = request.session.get('user_code')

    # 로그인 확인
    if not user_code:
        return RedirectResponse(
            url='/board/plans',
            status_code=303
        )

    # 제목 및 본문 검사
    if not board_title.strip() or not board_content.strip():
        return RedirectResponse(
            url=f'/board/plans/edit/{board_code}',
            status_code=303
        )

    try:

        # 게시글 확인
        sql_chk = text('''
            select board_code
            from board_posts
            where board_code = :board_code
            and user_code = :user_code
            and board_type = 'PLAN'
        ''')

        board = session.exec(
            sql_chk,
            params={
                'board_code': board_code,
                'user_code': user_code
            }
        ).mappings().fetchone()

        if not board:
            return RedirectResponse(
                url='/board/plans',
                status_code=303
            )

        # 게시글 수정
        sql_update = text('''
            update board_posts
            set
                board_content = :board_content,
                board_title = :board_title,
                board_private = :board_private
            where board_code = :board_code
            and user_code = :user_code
            and board_type = 'PLAN'
        ''')

        session.exec(
            sql_update,
            params={
                'board_content': board_content,
                'board_title': board_title,
                'board_private': board_private,
                'board_code': board_code,
                'user_code': user_code
            }
        )

        session.commit()

    except Exception as e:

        session.rollback()

        print("*" * 100)
        print("여행 계획 공유 수정 오류:", e)
        print("*" * 100)

        return RedirectResponse(
            url=f'/board/plans/edit/{board_code}',
            status_code=303
        )

    return RedirectResponse(
        url=f'/board/plans/detail/{board_code}',
        status_code=303
    )



@router.post('/plan/share')
def plan_share(
    request: Request,
    board_title: str = Form(...), #제목
    board_content: str = Form(...), #본문
    board_private: int = Form(), # 공개 여부 
    board_rating: int = Form(...),
    plan_code:int = Form(...),
    board_file: list[UploadFile] = File(default=[]), # 파일 업로드할 떄 사용할거
    session: Session = Depends(get_session) #
):
    
    user_code = request.session.get('user_code')
    print("게시글 등록 페이지 들어왔니?")
    
    # 게시글 코드 생성
    sql_no = text('''
        SELECT MAX(board_code)
        FROM board_posts
    ''')

    result = session.execute(sql_no).scalar()

    # 방어 코드
    if result is None:
        board_code = 1
    else:
        board_code = result + 1
        
    # 스케쥴 타이틀을 조회한다
    
    title=text('''
      select * 
        from board_posts as bp
        join travel_plans as tp
        on bp.plan_code = tp.plan_code
        join travel_schedules as ts
        on bp.plan_code = ts.plan_code
        where board_type = 'REVIEW'
        and bp.plan_code =:plan_code
        and bp.user_code=:user_code             
               
    ''')
    title_result=session.exec(
        title,
        params={
            'user_code':user_code,
            'plan_code':plan_code
        }
    ).mappings().fetchall()
    
    tags=''
    '''
    [
        {
            'a' : 'a',
            'b' : 'b'
        },
        {
            'c' : 'c',
            'd' : 'd'
        } 
    ]
    
    [0] = {
        'a' : 'a',
        'b' : 'b'
    }
    
    [1] = {
        'c' : 'c',
        'd' : 'd'
    }
    '''
    
    # a = a + 2
    #abc #d #d
    
    # tags 잘 나오는지 테스트 하는 곳
    for title in title_result:
        tags+='#'+title['schedule_title']+' '
    print('-----------------------------------------------')    
    print('tags 잘 나오니?: ',tags)
    print('-----------------------------------------------')    

    # 게시글 먼저 등록
    sql_insert = text('''
        INSERT INTO board_posts
        (
            board_code,
            user_code,
            board_title,
            board_type,
            board_content,
            board_rating,
            board_created_at,
            board_private,
            plan_code
        )
        VALUES
        (
            :board_code,
            :user_code,
            :board_title,
            :board_type,
            :board_content,
            :board_rating,
            NOW(),
            :board_private,
            :plan_code
        )
    ''')

    session.exec(
        
        sql_insert,
        params=
        {
            'board_code': board_code,
            'user_code': user_code,
            'board_type': 'PLAN',
            'board_title': board_title,
            'board_content': board_content+'\n'+'\n'+tags
            ,
            'board_rating':board_rating,
            'board_private': board_private,
            'plan_code':plan_code
        }
    )
    # board_content여기에다가 + 해서 넣기
    
     # 이미지 저장 경로 설정
    BASE_DIR = Path(__file__).resolve().parent.parent

    UPLOAD_DIR = BASE_DIR / 'assets' / 'uploads'
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    
    # 첨부 파일 반복 처리함
    for file in board_file:

        if file.filename:

            # 원본 파일명 추출
            FILENAME_ORIG = Path(file.filename).name

            # 중복 방지 UUID
            FILENAME_SAFE = f'{uuid.uuid4().hex}_{FILENAME_ORIG}'

            # 실제 저장 경로
            TARGET_PATH = UPLOAD_DIR / FILENAME_SAFE

            # 서버에 파일 저장
            with TARGET_PATH.open('wb') as buffer:
                shutil.copyfileobj(file.file, buffer)

            # DB에 저장할 파일 경로
            board_image = f'/assets/uploads/{FILENAME_SAFE}'

            # 첨부파일 테이블 INSERT
            sql_file = text('''
                INSERT INTO board_files
                (
                    board_file,
                    board_code
                )
                VALUES
                (
                    :board_file,
                    :board_code
                )
            ''')

            session.exec(
                sql_file,
                params=
                {
                    'board_file': board_image,
                    'board_code': board_code
                }
            )

    # 모든 작업 완료 후 커밋
    session.commit()

    return HTMLResponse(
                content=f'''
                 <script>
                        alert('계획 공유가 완료되었습니다!');
                    location.href='/board/plans'    
                </script>
                    '''           
    ) 

# 삭제

@router.post("/plans/cutcutcut/{board_code}")
def board_cut(
    request: Request,
    board_code: int,
    session: Session = Depends(get_session)
):
    user_code = request.session.get('user_code')

    if not user_code:
        return RedirectResponse(
            url='/board/plans',
            status_code=303
        )

    try:
        # 댓글 삭제 (자식 댓글부터 삭제)
        sql_cut_reple = text('''
            DELETE FROM board_comments
            WHERE board_code = :board_code
            AND NOT EXISTS (
                SELECT *
                FROM (
                    SELECT board_parent_comment_code
                    FROM board_comments
                    WHERE board_parent_comment_code IS NOT NULL
                ) AS bpc
                WHERE bpc.board_parent_comment_code =
                    board_comments.board_comment_code
            )
        ''')

        while True:
            result = session.exec(
                sql_cut_reple,
                params={
                    'board_code': board_code
                }
            )

            if result.rowcount == 0:
                break

        # 북마크 삭제
        bookmark_cut = text('''
            DELETE FROM board_bookmarks
            WHERE  board_code = :board_code
        ''')

        cut_result = session.exec(
            bookmark_cut,
            params={
                'board_code': board_code
            }
        )
        #  디버깅용 프린트문 
        # print("삭제된 북마크 개수:", cut_result.rowcount)

        #  추천 / 비추천 이력 삭제
        reaction_cut = text('''
            DELETE FROM board_reactions
            WHERE board_code = :board_code
        ''')

        session.exec(
            reaction_cut,
            params={
                'board_code': board_code
            }
        )
        # 이미지 삭제
        
        img_cut=text(
            '''
            DELETE from board_files
            where board_code=:board_code
            '''
            
        )
        img_cut_result=session.exec(
            img_cut,
            params={
                'board_code':board_code
            }
        )
        print("삭제된 이미지 개수:", img_cut_result.rowcount)
        
        # 신고이력도 지워버리기
        
        report_cut=text(
            '''
            delete from board_reports
             WHERE board_code = :board_code 
            '''
            
        )
        report_result=session.exec(
            report_cut,
            params={
                'board_code':board_code
            }
        )

        # 게시글 삭제
        sql_cut = text('''
            DELETE FROM board_posts
            WHERE board_code = :board_code
            AND user_code = :user_code
        ''')

        result = session.exec(
            sql_cut,
            params={
                'board_code': board_code,
                'user_code': user_code
            }
        )
        print('삭제된 게시 글 수는 몇개일 까요오오옷', result.rowcount)

        if result.rowcount == 0:
            session.rollback()
            print('삭제 실패...')
            return RedirectResponse(
                url='/board/plans',
                status_code=303
            )

        # 모든 삭제가 성공했을 때 한 번만 커밋
        session.commit()

        print('게시글 삭제 성공!')

    except Exception as e:
        session.rollback()
        print('게시글 삭제 오류:', e)
        
    return HTMLResponse(
                content=f'''
                <script>
                    alert('게시글 삭제가 완료되었습니다.');
                location.href='/board/plans'    
                </script>
                '''     
            )
