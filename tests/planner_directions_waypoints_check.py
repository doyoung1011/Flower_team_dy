"""planner_directions의 카카오모빌리티 다중 경유지 요청 계약을 모의 검증한다."""
import ast
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / "router/planner_router.py").read_text(encoding="utf-8")
tree = ast.parse(source)
node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "planner_directions")
module = ast.Module(body=[node], type_ignores=[])

class FakeResponse:
    def raise_for_status(self):
        pass
    def json(self):
        return {
            "routes": [{
                "result_code": 0,
                "summary": {"distance": 12000, "duration": 1800, "fare": {"taxi": 15000, "toll": 0}},
                "sections": [{"roads": [{"vertexes": [127.0, 37.0, 127.1, 37.1]}]}],
            }]
        }

calls = []
class FakeRequests:
    class HTTPError(Exception):
        response = None
    class RequestException(Exception):
        pass
    @staticmethod
    def post(url, **kwargs):
        calls.append((url, kwargs))
        return FakeResponse()

from typing import Any
class State: pass
namespace = {"os": __import__("os"), "requests": FakeRequests, "State": State, "Any": Any}
exec(compile(module, str(ROOT / "router/planner_router.py"), "exec"), namespace)
namespace["os"].environ["KAKAO_REST_API_KEY"] = "test-key"
state = SimpleNamespace(
    search_condition={"movement": "자가용"},
    plan_options=[{
        "option_id": 1,
        "days": [{"day": 1, "places": [
            {"place_title": "출발지", "place_longitude": 127.0, "place_latitude": 37.0},
            {"place_title": "경유지", "place_longitude": 127.05, "place_latitude": 37.05},
            {"place_title": "도착지", "place_longitude": 127.1, "place_latitude": 37.1},
        ]}],
    }],
)
result = namespace["planner_directions"](state)
assert calls, "카카오 길찾기 요청이 발생하지 않았습니다."
url, kwargs = calls[0]
assert url.endswith("/v1/waypoints/directions"), url
assert kwargs["json"]["origin"]["x"] == 127.0
assert kwargs["json"]["origin"]["y"] == 37.0
assert kwargs["json"]["destination"]["x"] == 127.1
assert kwargs["json"]["waypoints"][0]["name"] == "경유지"
assert kwargs["headers"]["Authorization"] == "KakaoAK test-key"
route = result["plan_options"][0]["days"][0]["directions"][0]
assert route["status"] == "completed"
assert route["path"] == [[127.0, 37.0], [127.1, 37.1]]
assert route["distance_m"] == 12000
print("[PASS] 다중 경유지 POST 요청, X/Y 좌표, 도로 vertexes 파싱")
