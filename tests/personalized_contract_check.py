from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
router = (ROOT / "router" / "planner_router.py").read_text(encoding="utf-8")
input_html = (ROOT / "pages" / "planner" / "input.html").read_text(encoding="utf-8")
travel_list = (ROOT / "pages" / "travel" / "list.html").read_text(encoding="utf-8")
travel_detail = (ROOT / "pages" / "travel" / "detail.html").read_text(encoding="utf-8")
personalized_js = (ROOT / "js" / "planner" / "personalized.js").read_text(encoding="utf-8")

checks = {
    "CBF endpoint exists": '@router.post("/planner/personalized/cbf")' in router,
    "CF endpoint exists": '@router.post("/planner/personalized/cf")' in router,
    "bookmark GET endpoint exists": '@router.get("/planner/personalized/bookmarks")' in router,
    "bookmark POST endpoint exists": '@router.post("/planner/personalized/bookmark")' in router,
    "CF uses activity overlap candidates": "_load_cf_candidates(str(session_user))" in router,
    "CBF uses hybrid travel search": "travel_hybrid_search(" in router and 'item["recommendation_source"] = "CBF"' in router,
    "selected place code passed into planner form": 'name="place_code"' in input_html,
    "selected place is forced into candidates": 'forced_place["recommendation_source"] = "USER_SELECTED"' in router,
    "selected place required in each itinerary": '필수 방문지' in router and 'recommendation_source": "USER_SELECTED"' in router,
    "travel list sends place code": "/planner?place_code={{ place.place_code }}" in travel_list,
    "travel detail sends place code": "/planner?place_code={{ travel_detail.place_code }}" in travel_detail,
    "personalized card planner link uses returned place code": "`/planner?place_code=${encodeURIComponent(placeCode)}`" in personalized_js,
}
for label, passed in checks.items():
    print(f"[{'PASS' if passed else 'FAIL'}] {label}")
if not all(checks.values()):
    raise SystemExit(1)
