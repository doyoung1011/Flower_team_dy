from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
router = (ROOT / 'router/planner_router.py').read_text(encoding='utf-8')
template = (ROOT / 'pages/planner/result.html').read_text(encoding='utf-8')
script = (ROOT / 'js/planner/result.js').read_text(encoding='utf-8')
css = (ROOT / 'css/planner/pages.css').read_text(encoding='utf-8')

checks = {
    'result route passes JavaScript map key': 'kakao_map_app_key' in router and 'KAKAO_MAP_API_KEY' in router,
    'REST key kept server-side': 'os.getenv("KAKAO_REST_API_KEY") or os.getenv("KAKAO_API_KEY")' in router and 'from config import KAKAO_MAP_API_KEY' not in router[router.index('def planner_directions'):router.index('def planner_reviewer')],
    'Kakao Maps SDK loaded with app key': 'dapi.kakao.com/v2/maps/sdk.js?appkey=' in template,
    'real map container exists': 'id="planner-result-map" class="planner-kakao-map"' in template,
    'numbered overlays are created': 'new kakao.maps.CustomOverlay' in script,
    'road geometry is drawn': 'route.path' in script and 'new kakao.maps.Polyline' in script,
    'missing coordinates handled': '방문지 좌표가 없어 지도에 표시할 수 없습니다.' in script,
    'responsive map style exists': '.planner-kakao-map' in css,
}
for label, passed in checks.items():
    print(f"[{'PASS' if passed else 'FAIL'}] {label}")
if not all(checks.values()):
    raise SystemExit(1)
