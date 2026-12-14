"""Planner 정적 계약 검사. 프로젝트 루트에서 python tests/planner_contract_check.py 실행."""

from pathlib import Path
import ast
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)
    print(f"[PASS] {message}")


router_path = ROOT / "router" / "planner_router.py"
input_html_path = ROOT / "pages" / "planner" / "input.html"
input_js_path = ROOT / "js" / "planner" / "input.js"
result_html_path = ROOT / "pages" / "planner" / "result.html"
result_js_path = ROOT / "js" / "planner" / "result.js"
travel_router_path = ROOT / "router" / "travel_router.py"

router_source = router_path.read_text(encoding="utf-8")
input_html = input_html_path.read_text(encoding="utf-8")
input_js = input_js_path.read_text(encoding="utf-8")
result_html = result_html_path.read_text(encoding="utf-8")
result_js = result_js_path.read_text(encoding="utf-8")
travel_source = travel_router_path.read_text(encoding="utf-8")

ast.parse(router_source)
check(True, "planner_router.py Python 구문")

input_ids = set(re.findall(r'\bid="([^"]+)"', input_html))
used_ids = set(re.findall(r"byId\('([^']+)'\)", input_js))
check(not (used_ids - input_ids), "input.js에서 참조하는 DOM ID")

check('name="budget_currency"' in input_html, "일반 예산 통화 필드")
check('name="hotel_currency"' in input_html, "숙박 통화 필드 분리")
check("input[name], select[name], textarea[name]" in input_js, "input/select/textarea 수집")
check("name === 'additional_answer'" in input_js, "추가 답변은 최초 입력에서 제외")
check('name="destination_recommendation"' in input_html, "목적지 미정 시 지역 추천 선택 필드")
check("additionalAnswerHistory.join" in input_js, "여러 차례 추가 답변 누적")
check('state.ml_input_quality != "complete"' in router_source, "ML 입력 미완성 시 예측 생략")
check('getMidLandFcst' in router_source and 'getMidTa' in router_source, "기상청 중기예보 API 분기")
check('WEATHER_ALTERNATIVE' in router_source, "악천후 실내 대체 후보 처리")
check('https://dapi.kakao.com/v2/routing/publictraffic' in router_source, "카카오 대중교통 REST 길찾기 연결")
check('https://apis-navi.kakaomobility.com/v1/directions' in router_source, "카카오모빌리티 자동차 REST 길찾기 연결")
directions_source = router_source[router_source.index('def planner_directions'):router_source.index('def planner_reviewer')]
check('os.getenv("KAKAO_REST_API_KEY"' in directions_source and 'from config import KAKAO_MAP_API_KEY' not in directions_source, "지도 JS 키와 REST 키 분리")
check('transit_routes' in directions_source and 'landingURL' in directions_source, "대중교통 소요시간·환승·요금 응답 처리")
check('requests.get(' in directions_source, "카카오 길찾기 GET 요청")
check('@router.post("/planner/save")' in router_source, "AI 추천 일정 저장 API")
check('travel_plan_history' in router_source and 'INITIAL_SAVE' in router_source, "AI 생성 이력 저장")
save_button_matches = re.findall(r'<button[^>]*data-action="(?:save-new-plan|save-and-share)"[^>]*>', result_html)
check(len(save_button_matches) == 2 and all('disabled' not in button for button in save_button_matches), "결과 화면 저장 버튼 활성화")
check("fetch('/planner/save'" in result_js, "결과 화면 저장 API 호출")
check('weather-alternative-list' in result_html and 'weather-alternative-list' in result_js, "결과 화면 실내 대체 후보 표시")

required_nodes = (
    "query_node", "additional_query", "ml_input_node", "ml_node",
    "search_handoff_node", "region_recommendation_node", "weather_handoff_node",
    "planner_node", "directions_node", "reviewer_node",
)
for node in required_nodes:
    check(f'graph.add_node("{node}"' in router_source, f"Graph 노드: {node}")
    check(node in input_js or node in result_js, f"JS 응답 계약: {node}")

route_templates = re.findall(
    r'@router\.get\("([^"]+)"\)\s*\ndef\s+\w+\(request: Request\):\s*\n\s*return templates\.TemplateResponse\(request=request, name="([^"]+)"\)',
    router_source,
)
for _, template_name in route_templates:
    check((ROOT / template_name).exists(), f"라우트 템플릿 존재: {template_name}")

check('def travel_hybrid_search(' in travel_source, "기존 Elasticsearch 검색 함수 연결 대상 존재")
check('/js/planner/result.js' in result_html, "결과 페이지 result.js 연결")
check('planner_node?.plan_options' in result_js, "결과 페이지 일정 응답 연결")

node = shutil.which("node")
if node:
    for js_path in (input_js_path, result_js_path):
        result = subprocess.run([node, "--check", str(js_path)], capture_output=True, text=True)
        check(result.returncode == 0, f"JavaScript 구문: {js_path.relative_to(ROOT)}")
else:
    print("[SKIP] Node.js가 없어 JavaScript 구문 검사는 생략했습니다.")

print("\nPlanner 정적 계약 검사 완료.")
