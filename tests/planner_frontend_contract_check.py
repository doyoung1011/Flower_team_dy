"""Planner 화면/라우트/JS 연결에 대한 정적 계약 검사.
실제 MariaDB, Elasticsearch, Kakao API, 브라우저 동작 검사를 대체하지 않는다.
프로젝트 루트에서 python tests/planner_frontend_contract_check.py 실행.
"""
from pathlib import Path
import ast
from jinja2 import Environment

ROOT = Path(__file__).resolve().parents[1]

def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")

# Python 문법 검사
for path in (ROOT / "router").glob("*.py"):
    ast.parse(path.read_text(encoding="utf-8"), filename=str(path))

# Jinja 템플릿 파싱
for relative in (
    "pages/planner/personalized.html",
    "pages/planner/option_detail.html",
    "pages/planner/result.html",
):
    Environment().parse(read(relative))

router = read("router/planner_router.py")
personalized = read("pages/planner/personalized.html")
personalized_js = read("js/planner/personalized.js")
input_js = read("js/planner/input.js")
result_js = read("js/planner/result.js")
option_js = read("js/planner/option_detail.js")
result_html = read("pages/planner/result.html")

# Personalized page uses an existing card as a cloneable template; live data is rendered by JS.
assert 'data-component="travel-card"' in personalized
assert "querySelector('.travel-card')?.cloneNode(true)" in personalized_js
assert 'function renderPlaces(places)' in personalized_js
assert 'travelGrid.replaceChildren(...cards)' in personalized_js
assert '`/travel/detail?place_code=${encodeURIComponent(placeCode)}`' in personalized_js
assert '`/planner?place_code=${encodeURIComponent(placeCode)}`' in personalized_js
assert "data-action=\"travel-bookmark\"" in personalized
assert "fetch(`/planner/personalized/${method}`" in personalized_js

# Planner region and selected-place contracts.
for region in ("서울특별시", "부산광역시", "대구광역시", "제주특별자치도", "강원특별자치도", "전라남도"):
    assert region in personalized
assert 'place_code' in router and '필수방문지' in router
assert 'forced_region' in router and 'destination = forced_region' in router

# Input draft restore and new-plan flow are kept separate.
assert 'flowerPlannerInputDraft' in input_js
assert 'restore=1' in result_html
assert 'flowerPlannerSelectedOption' in result_js and 'flowerPlannerSelectedOption' in option_js

# Result screen consumes planner directions and presents REST-derived public-transit details.
assert 'directions_node?.plan_options' in result_js
assert 'transit_routes' in result_js
assert 'transit_url' in result_js and 'map_url' in result_js
assert "fetch('/planner/save'" in result_js
assert '@router.post("/planner/save")' in router
assert '@router.post("/planner/langgraph_test")' in router

print("Planner front-end contract checks: PASS")
print("- Jinja template parsing: PASS")
print("- Python router AST: PASS")
print("- Personalized dynamic card rendering: PASS")
print("- Selected place / region contract: PASS")
print("- Input draft and restore contract: PASS")
print("- Result screen / route data contract: PASS")
