"""board 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates
from fastapi import Depends,UploadFile,File
from sqlmodel import Session
from config import DATABASE_URL
from sqlalchemy import text
from datetime import datetime
from fastapi.responses import RedirectResponse

from sqlmodel import create_engine, Session
from fastapi import APIRouter, Request, Depends, Form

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

@router.get("/board/free/detail/{board_code}")
def board_free_detail(
    request: Request,
    board_code:int,
    session: Session = Depends(get_session)
    ):
    print("잘 접속되었는지?")
    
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
            'reple_list':reple_list
            }, 
        name="pages/board/free/detail.html"
        )

# ==========================================
# 게시글 신고 라우팅
# ==========================================

@router.get("/board/report")
def board_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/report.html")



# ==========================================
# 글쓰기 화면 들어가지는 거까지
# ==========================================
@router.get("/board/free/write")
def board_free_write(request: Request):
    print("정상 작동인건지?")
    return templates.TemplateResponse(request=request, 
            name="pages/board/free/write.html",
            context={
               'user_id': request.session.get('user_id'),
               
            }
                    )
    
    
# ==========================================
# 댓글 및 대댓글 등록
# ==========================================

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
      
    
# ==========================================
# 게시글 등록하기(첨부 파일은 나중에 )
# ==========================================    
@router.post('/board/free/write')
def board_free(
    request:Request,
    board_title:str=Form(),
    board_content:str=Form(),
    board_private:int=Form(),
    session: Session = Depends(get_session)

):
    # 세션에서 유저 코드를 가져옴
    
    user_code=request.session.get('user_code')
    
    print("게시글 등록 페이지 들어왔니?")
    sql_no=text('''
           select max(board_code)
           from board_posts               
                ''')
    
    result=session.execute(sql_no).scalar()
    
    #방어 코드
    if result is None:
         board_code=1
    else:
        board_code=result+1
        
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
    session.execute(
        sql_insert,{
         'board_code':board_code,
         'user_code':user_code,
         'board_type': 'FREE',
         'board_title':board_title,
         'board_content':board_content,
         'board_private':board_private,   
        }
    )
    
    session.commit()
    
    return RedirectResponse(
        url='/board/free',
        status_code=303
    )
    
#게시글 삭제: 내가 쓴 게시글에 한하여 삭제한다.    
    

@router.post('/free/{board_code}/delete')
def board_cut(
    request: Request,
    board_code: int,
    session: Session = Depends(get_session)
):
    # 세션에서 user_code를 가져옴
    user_code = request.session.get('user_code')

    # 댓글 삭제하기
    try:
        sql_cut_reple = text(
            '''
            DELETE FROM board_comments
            WHERE board_code = :board_code
            AND NOT EXISTS  (
                SELECT 1
                FROM (
                    SELECT board_parent_comment_code
                    FROM board_comments
                    WHERE board_parent_comment_code IS NOT NULL
                ) AS bpc
                WHERE bpc.board_parent_comment_code =
                    board_comments.board_comment_code
            )
            '''
        )

        while True:
            result = session.exec(
                sql_cut_reple,
                params={
                  'board_code':board_code  
                }

            )
            
            # 삭제할 댓글이 없으면 종료함
            
            if result.rowcount==0:
                break

        
    except Exception as e:
        print(e,"에러발생")

    # 게시글을 삭제하는 부분
    sql_cut = text('''
        DELETE FROM board_posts
        WHERE board_code = :board_code
        AND user_code = :user_code
    ''')

    result = session.execute(
        sql_cut,
        {
            'board_code': board_code,
            'user_code': user_code
        }
    )

    if result.rowcount == 0:
        session.rollback()
        print('삭제 실패...')
        return RedirectResponse(
            url='/board/free',
            status_code=303
        )

    session.commit()
    print('삭제 성공!')

    # 삭제하고 나서 게시판 목록으로 이동함
    return RedirectResponse(
        url='/board/free',
        status_code=303
    )
    
# print('삭제되었스빈다')



# 죄다 임시저장이 있으므로 임시저장하는 곳도 생각해서 코딩하기
# ==========================================
# 해당 게시글에 대한 수정하기
# ==========================================
# @router.get("/board/free/edit/{board_code}")
@router.get("/board/free/edit")
def board_free_edit(
    request: Request,
    board_code:int,
    session: Session = Depends(get_session)
    ):
    
    
    print(board_code)
    
    print('접속했니?')
    
    
    user_code=request.session.get('user_code')
    
    # sql=text(
    #     '''
    #     select
    #         board_code
    #         board_title,
    #         board_content,
    #         board_private,
    #         board_updated_at,
    #         board_file
    #     from board_posts
    #     join board_files using(board_code)    
        
    #     where (board_code=:board_code)
             
        
        
      
    #     '''
    #     )
    
    sql = text('''
        select * from board_posts    
        where board_code = :board_code       
    ''')
    
    result = session.execute(sql,{
        'board_code' : board_code
    }).mappings().fetchone()    
    
    #만약에 아니면 튕겨내기
    if user_code != result['user_code']:
    # if not user_code :
        return RedirectResponse(
            url='/board/free'
        )
    
    return templates.TemplateResponse(
        request=request, 
        name="pages/board/free/edit.html",
        context={
            'result':result
        })

# 
# @router.post("/board/free/edit/done")
# async def board_free_edit(
    
#     request: Request
# ):
    
#     data = await request.json()
#     print(data)
    
#     return {
#         'result' : 'success'
#     }



# 내가 쓴 글에 대해서 수정하기

@router.post("/board/free/edit")
def board_free_ADD(
    request: Request,
    board_code:int= Form(),
    board_title:str = Form(),
    board_content:str = Form(),
    board_private:int=Form(),
    # board_file_code: list[UploadFile] = File(default=[]),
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
    # 
    
    sql_chk=text(
        '''
        select 
         board_code,
         board_content,
         board_title
        from board_posts
        where board_code=:board_code    
         
        '''
        )
    board=session.exec(
        sql_chk,
        params={
            'board_code':board_code
            
            
        }
    ).mappings().fetchone()
    
    # 게시글 수정하기
    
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
       'user_code':user_code
       
       
          
      }  
    )
    # 변경사항 확정
    session.commit()
    
    return RedirectResponse(
        url=f'/board/free/detail/{board_code}',
        status_code=303
    )

#신고 버튼

@router.get('/board/report')
def free_board_report(
    request:Request,
    board_code:int,
    report_reason:str=Form(...),
    session: Session = Depends(get_session)
    
): 
    
    # 사용자 검증
    user_code=request.session.get('user_code')
    
    # 신고 대상 게시글 확인하기
    
    sql_chk=text(
        '''
        select board_code
        from board_posts
        where board_code=:board_code
        
        '''
        
    )
    
    report=session.exec(
        sql_chk,
        params={
          'board_code':board_code  
        }
        
    )
    

    
    
    

























































@router.get("/board/reviews")
def board_review_list(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/list.html")

@router.get("/board/reviews/detail")
def board_review_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/detail.html")

@router.get("/board/reviews/edit")
def board_review_edit(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/edit.html")

@router.get("/board/reviews/itinerary")
def board_review_itinerary(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/itinerary.html")

@router.get("/board/plans")
def board_plan_list(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/list.html")

@router.get("/board/plans/write")
def board_plan_write(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/write.html")

@router.get("/board/plans/detail")
def board_plan_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/detail.html")

@router.get("/board/plans/edit")
def board_plan_edit(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/edit.html")

@router.get("/board/plans/itinerary")
def board_plan_itinerary(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/itinerary.html")

@router.get("/board/reviews/write")
def board_review_write(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/write.html")

@router.get("/board/free/posts/2")
def board_free_detail_2(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_2.html")

@router.get("/board/free/posts/3")
def board_free_detail_3(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_3.html")

@router.get("/board/free/posts/4")
def board_free_detail_4(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_4.html")

@router.get("/board/free/posts/5")
def board_free_detail_5(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_5.html")

@router.get("/board/free/posts/6")
def board_free_detail_6(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_6.html")

@router.get("/board/free/posts/7")
def board_free_detail_7(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_7.html")

@router.get("/board/free/posts/8")
def board_free_detail_8(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_8.html")

@router.get("/board/free/posts/9")
def board_free_detail_9(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_9.html")

@router.get("/board/free/posts/10")
def board_free_detail_10(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_10.html")

@router.get("/board/reviews/posts/2")
def board_review_detail_2(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/detail_2.html")

@router.get("/board/reviews/posts/3")
def board_review_detail_3(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/detail_3.html")

@router.get("/board/reviews/posts/4")
def board_review_detail_4(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/detail_4.html")

@router.get("/board/reviews/posts/5")
def board_review_detail_5(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/detail_5.html")

@router.get("/board/reviews/posts/6")
def board_review_detail_6(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/detail_6.html")

@router.get("/board/plans/posts/2")
def board_plan_detail_2(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/detail_2.html")

@router.get("/board/plans/posts/3")
def board_plan_detail_3(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/detail_3.html")

@router.get("/board/plans/posts/4")
def board_plan_detail_4(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/detail_4.html")

@router.get("/board/plans/posts/5")
def board_plan_detail_5(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/detail_5.html")

@router.get("/board/plans/posts/6")
def board_plan_detail_6(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/detail_6.html")

@router.get("/board/reviews/detail/report")
def board_review_detail_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/detail_report.html")

@router.get("/board/plans/detail/report")
def board_plan_detail_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/detail_report.html")

@router.get("/board/free/posts/2/report")
def board_free_detail_2_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_2_report.html")

@router.get("/board/free/posts/3/report")
def board_free_detail_3_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_3_report.html")

@router.get("/board/free/posts/4/report")
def board_free_detail_4_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_4_report.html")

@router.get("/board/free/posts/5/report")
def board_free_detail_5_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_5_report.html")

@router.get("/board/free/posts/6/report")
def board_free_detail_6_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_6_report.html")

@router.get("/board/free/posts/7/report")
def board_free_detail_7_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_7_report.html")

@router.get("/board/free/posts/8/report")
def board_free_detail_8_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_8_report.html")

@router.get("/board/free/posts/9/report")
def board_free_detail_9_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_9_report.html")

@router.get("/board/free/posts/10/report")
def board_free_detail_10_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail_10_report.html")

@router.get("/board/reviews/posts/2/report")
def board_review_detail_2_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/detail_2_report.html")

@router.get("/board/reviews/posts/3/report")
def board_review_detail_3_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/detail_3_report.html")

@router.get("/board/reviews/posts/4/report")
def board_review_detail_4_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/detail_4_report.html")

@router.get("/board/reviews/posts/5/report")
def board_review_detail_5_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/detail_5_report.html")

@router.get("/board/reviews/posts/6/report")
def board_review_detail_6_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/detail_6_report.html")

@router.get("/board/plans/posts/2/report")
def board_plan_detail_2_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/detail_2_report.html")

@router.get("/board/plans/posts/3/report")
def board_plan_detail_3_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/detail_3_report.html")

@router.get("/board/plans/posts/4/report")
def board_plan_detail_4_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/detail_4_report.html")

@router.get("/board/plans/posts/5/report")
def board_plan_detail_5_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/detail_5_report.html")

@router.get("/board/plans/posts/6/report")
def board_plan_detail_6_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/detail_6_report.html")

@router.get("/board/reviews/posts/2/itinerary")
def board_review_itinerary_2(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/itinerary_2.html")

@router.get("/board/reviews/posts/3/itinerary")
def board_review_itinerary_3(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/itinerary_3.html")

@router.get("/board/reviews/posts/4/itinerary")
def board_review_itinerary_4(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/itinerary_4.html")

@router.get("/board/reviews/posts/5/itinerary")
def board_review_itinerary_5(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/itinerary_5.html")

@router.get("/board/reviews/posts/6/itinerary")
def board_review_itinerary_6(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/review/itinerary_6.html")

@router.get("/board/plans/posts/2/itinerary")
def board_plan_itinerary_2(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/itinerary_2.html")

@router.get("/board/plans/posts/3/itinerary")
def board_plan_itinerary_3(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/itinerary_3.html")

@router.get("/board/plans/posts/4/itinerary")
def board_plan_itinerary_4(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/itinerary_4.html")

@router.get("/board/plans/posts/5/itinerary")
def board_plan_itinerary_5(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/itinerary_5.html")

@router.get("/board/plans/posts/6/itinerary")
def board_plan_itinerary_6(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/plan/itinerary_6.html")
