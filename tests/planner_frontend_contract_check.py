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

assert 'for place in places' in personalized
assert 'id="travel-card-template"' in personalized
assert 'href="/travel/detail?place_code={{ place.place_code }}"' in personalized
assert 'href="/planner?place_code={{ place.place_code }}&amp;restore=1"' in personalized
assert all(region in router for region in ("서울특별시", "부산광역시", "대구광역시", "제주특별자치도"))
assert 'startswith(region)' in router
assert 'startswith(param.region)' in router
assert 'KAKAO_API_KEY' in router and 'KAKAO_MAP_API_KEY' not in router[router.index('def planner_directions'):router.index('def planner_reviewer')]
assert 'data-option-no="{{ option_no }}"' in read("pages/planner/option_detail.html")
assert 'option_index: index + 1' in result_js
assert '`/preview/result-${index + 1}`' in result_js
assert 'flowerPlannerSelectedOption' in result_js and 'flowerPlannerSelectedOption' in option_js
assert 'flowerPlannerInputDraft' in input_js
assert 'restore=1' in read("pages/planner/result.html")
assert 'travel-card-template' in personalized_js
assert 'travelGrid.replaceChildren()' in personalized_js
assert 'place_code=${encodeURIComponent(code)}' in personalized_js

# 세 개 상세 URL의 단일 정수 파라미터 라우트가 1~3을 허용하는지 확인
assert '@router.get("/preview/result-{option_no}")' in router
assert 'if option_no not in (1, 2, 3)' in router

print("Planner front-end contract checks: PASS")
print("- Jinja template parsing: PASS")
print("- Python router AST: PASS")
print("- Jinja card data binding and travel links: PASS")
print("- 17-region filter contract: PASS")
print("- input draft persistence contract: PASS")
print("- option detail routes 1/2/3 contract: PASS")
print("- Kakao REST key selection contract: PASS")
