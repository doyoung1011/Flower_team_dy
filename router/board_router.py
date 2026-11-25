"""board 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

@router.get("/board/free")
def board_free_list(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/list.html")

@router.get("/board/free/detail")
def board_free_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/detail.html")

@router.get("/board/report")
def board_report(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/report.html")

@router.get("/board/free/write")
def board_free_write(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/write.html")

@router.get("/board/free/edit")
def board_free_edit(request: Request):
    return templates.TemplateResponse(request=request, name="pages/board/free/edit.html")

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
