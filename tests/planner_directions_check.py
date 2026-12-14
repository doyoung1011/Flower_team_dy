import sys, types, os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
# Stub optional project dependencies so this test exercises the planner node in isolation.
db=types.ModuleType('database'); db.get_session=lambda:None; sys.modules['database']=db
class DummyPrompt:
    def __or__(self,m): return self
class ChatPromptTemplate:
    @classmethod
    def from_messages(cls,m): return DummyPrompt()
lc=types.ModuleType('langchain_openai'); lc.ChatOpenAI=type('ChatOpenAI',(),{'__init__':lambda self,*a,**k:None}); sys.modules['langchain_openai']=lc
lcc=types.ModuleType('langchain_core'); lcp=types.ModuleType('langchain_core.prompts'); lcp.ChatPromptTemplate=ChatPromptTemplate
sys.modules['langchain_core']=lcc; sys.modules['langchain_core.prompts']=lcp
lg=types.ModuleType('langgraph'); lgg=types.ModuleType('langgraph.graph')
class DummyGraph:
    def __init__(self,*a,**k): pass
    def add_node(self,*a,**k): pass
    def add_edge(self,*a,**k): pass
    def add_conditional_edges(self,*a,**k): pass
    def compile(self): return self
lgg.StateGraph=DummyGraph; lgg.START='START'; lgg.END='END'; sys.modules['langgraph']=lg; sys.modules['langgraph.graph']=lgg
import router.planner_router as p

places=[
 {'place_title':'강릉역','place_longitude':128.901,'place_latitude':37.764},
 {'place_title':'안목해변','place_longitude':128.948,'place_latitude':37.772},
]
state=p.State(search_condition={'movement':'대중교통'}, plan_options=[{'option_id':'A','days':[{'day':1,'places':[dict(x) for x in places]}]}])
class Response:
 status_code=200
 def raise_for_status(self): pass
 def json(self):
  return {'status':'OK','properties':{'total':2,'landingURL':'https://map.kakao.com/test'},'routes':[{'properties':{'type':'BUS','totalDistance':5000,'totalTime':1800,'transfers':1,'fare':{'value':1500}},'steps':[{'properties':{'type':'BUS','guidance':'버스 202번','time':1200,'vehicles':[{'name':'202','type':'일반'}],'stops':[{'name':'강릉역'}]}}]}]}
old_get=p.requests.get
calls=[]
def fake_get(url, **kwargs): calls.append((url,kwargs)); return Response()
p.requests.get=fake_get
os.environ['KAKAO_REST_API_KEY']='rest-key-test'
out=p.planner_directions(state)
route=out['plan_options'][0]['days'][0]['directions'][0]
assert calls[0][0]=='https://dapi.kakao.com/v2/routing/publictraffic'
assert calls[0][1]['params']['start_x']==128.901 and calls[0][1]['params']['start_y']==37.764
assert route['status']=='completed' and route['transit_routes'][0]['duration_sec']==1800
assert route['transit_url']=='https://map.kakao.com/test'
assert out['directions_result']['status']=='completed'
print('[PASS] Kakao public transit REST route details and WGS84 coordinate order')

# No REST key: preserve a working official Kakao Map handoff rather than failing.
os.environ.pop('KAKAO_REST_API_KEY',None)
p.requests.get=lambda *a,**k: (_ for _ in ()).throw(AssertionError('API must not be called without key'))
out=p.planner_directions(state)
route=out['plan_options'][0]['days'][0]['directions'][0]
assert route['status']=='external_link' and 'map.kakao.com/link/by/traffic/' in route['transit_url']
assert out['directions_result']['status']=='external_link'
print('[PASS] Missing REST key falls back to Kakao Map transit route link')

# Driving route keeps using Kakao Mobility Directions and falls back to a Kakao Map link.
os.environ['KAKAO_REST_API_KEY']='rest-key-test'
car_state=p.State(search_condition={'movement':'자가용'}, plan_options=[{'option_id':'A','days':[{'day':1,'places':[dict(x) for x in places]}]}])
class CarResponse(Response):
 def json(self): return {'routes':[{'result_code':0,'summary':{'distance':10000,'duration':900,'fare':{'taxi':12000}}}]}
def car_get(url, **kwargs):
 assert url=='https://apis-navi.kakaomobility.com/v1/directions'
 return CarResponse()
p.requests.get=car_get
out=p.planner_directions(car_state)
route=out['plan_options'][0]['days'][0]['directions'][0]
assert route['status']=='completed' and route['distance_m']==10000 and route['map_url'].startswith('https://map.kakao.com/link/by/car/')
print('[PASS] Kakao Mobility driving route and map fallback URL')
p.requests.get=old_get
