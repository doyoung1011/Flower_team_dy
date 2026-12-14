from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
router = (ROOT / "router/planner_router.py").read_text(encoding="utf-8")
result_js = (ROOT / "js/planner/result.js").read_text(encoding="utf-8")
planner_css = (ROOT / "css/planner/pages.css").read_text(encoding="utf-8")

checks = {
    "LLM 일정 형식에 시작·종료 시각 포함": 'start_time' in router and 'end_time' in router and '09:00' in router and '10:30' in router,
    "LLM 일정 형식에 예산 포함": 'budget_estimate' in router and '15000' in router,
    "저장 요청 모델이 편집 제목과 공유 여부 수신": "plan_title: Optional[str] = None" in router and "share_after_save: bool = False" in router,
    "여행 시작일 기준으로 방문 날짜 계산": "start_date + timedelta(days=day_number - 1)" in router,
    "시작·종료 시각과 예산을 DB에 저장": '"schedule_start_time": visit_start' in router and '"schedule_end_time": visit_end' in router and '"schedule_budget": budget_value' in router,
    "결과 화면에 추천 시간과 예산 표시": "place.start_time && place.end_time" in result_js and "place.budget_estimate" in result_js,
    "스피너 회전 애니메이션": "animation: planner-spinner-rotate .75s linear infinite" in planner_css and "@keyframes planner-spinner-rotate" in planner_css,
    "hidden 상태에서 로딩 영역 숨김": ".planner-analysis-loading[hidden] { display: none !important; }" in planner_css,
}
for label, passed in checks.items():
    print(f"[{'PASS' if passed else 'FAIL'}] {label}")
if not all(checks.values()):
    raise SystemExit(1)
