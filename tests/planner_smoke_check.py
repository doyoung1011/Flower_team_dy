import sys, types, asyncio
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
# LangChain/LangGraph가 설치되지 않은 검사 환경에서도 순수 로직을 확인하기 위한 테스트용 스텁입니다.
# 실제 LLM, DB, Elasticsearch, KMA, Kakao API 연동을 검증하는 테스트는 아닙니다.
FAKE_LLM_CONTENT = None
class FakePrompt:
    def __or__(self, model):
        class Chain:
            async def ainvoke(self, values):
                if FAKE_LLM_CONTENT is not None:
                    return types.SimpleNamespace(content=FAKE_LLM_CONTENT)
                raise RuntimeError('mock model unavailable; fallback path expected')
        return Chain()
class FakeChatPromptTemplate:
    @classmethod
    def from_messages(cls, messages):
        # LangChain f-string 템플릿과 같은 방식으로 중괄호/변수 문법을 사전 검사한다.
        sample_values = {
            'question': '{}', 'previous': '{}', 'answer': '{}',
            'analysis': '{}', 'missing': '[]', 'days': 1,
            'groups': '[]', 'weather': '{}', 'anchor': '[]',
        }
        for _, template in messages:
            template.format(**sample_values)
        return FakePrompt()
class FakeChatOpenAI:
    def __init__(self,*args,**kwargs): pass
lc=types.ModuleType('langchain_openai'); lc.ChatOpenAI=FakeChatOpenAI; sys.modules['langchain_openai']=lc
lcc=types.ModuleType('langchain_core'); lcp=types.ModuleType('langchain_core.prompts'); lcp.ChatPromptTemplate=FakeChatPromptTemplate
sys.modules['langchain_core']=lcc; sys.modules['langchain_core.prompts']=lcp
lg=types.ModuleType('langgraph'); lgg=types.ModuleType('langgraph.graph')
class DummyGraph:
    def __init__(self,*a,**k): pass
    def add_node(self,*a,**k): pass
    def add_edge(self,*a,**k): pass
    def add_conditional_edges(self,*a,**k): pass
    def compile(self): return self
lgg.StateGraph=DummyGraph; lgg.START='START'; lgg.END='END'
sys.modules['langgraph']=lg; sys.modules['langgraph.graph']=lgg
import router.planner_router as p

# Destination checkbox and required-field normalization.
question={'origin':'서울','destination':'강릉','destination_recommendation':True,'start_date':'2026-12-14','end_date':'2026-12-15','people':'2','budget':'','budget_currency':'KRW','budget_basis':'전체 예산','movement':'자가용'}
analysis, missing=p._normalize_analysis({'분석결과':{}},question)
assert analysis['목적지'] is None
assert analysis['이동수단']=='자가용'
assert not any('목적지' in item for item in missing)

# Mid-term KMA regional mapping, including Gangwon east/west.
assert p._mid_region_code('강원특별자치도','강릉시 경포해변')=='11D20000'
assert p._mid_region_code('강원특별자치도','춘천시')=='11D10000'
assert p._mid_region_code('서울특별시','서울 종로구')=='11B00000'
assert p._mid_region_code('대전광역시','대전 유성구')=='11C10000'
assert p._mid_region_code('강원특별자치도','강원도') is None

# Top-three regional recommendation grouping.
st=p.State(result={'분석결과':{'목적지':None}}, place_candidates=[
 {'place_region':'강원도','place_code':1,'rrf_score':.3},
 {'place_region':'강원도','place_code':2,'rrf_score':.2},
 {'place_region':'부산광역시','place_code':3,'rrf_score':.4},
 {'place_region':'제주특별자치도','place_code':4,'rrf_score':.1},
])
regions=p.planner_region_recommendation(st)['region_recommendations']
assert len(regions)==3 and regions[0]['region']=='강원도'
st.region_recommendations=regions

# LLM unavailable fallback must still create region-specific options.
st.place_candidates=[
 {'place_region':'강원도','place_code':'a','place_title':'강릉 바다','place_longitude':128.9,'place_latitude':37.7},
 {'place_region':'부산광역시','place_code':'b','place_title':'해운대','place_longitude':129.1,'place_latitude':35.1},
 {'place_region':'제주특별자치도','place_code':'c','place_title':'성산일출봉','place_longitude':126.9,'place_latitude':33.4},
]
st.result={'분석결과':{'목적지':None,'여행시작일':'2026-12-14','여행종료일':'2026-12-14'}}
options=asyncio.run(p.planner_generate(st))['plan_options']
assert len(options)==3
assert {x['destination_region'] for x in options}=={'강원도','부산광역시','제주특별자치도'}

# Fixed destination: even if the LLM returns only one option, fill up to three distinct options.
fixed_candidates = [
 {'place_region':'강원도','place_code':f'p{i}','place_title':f'강릉 여행지 {i}', 'place_longitude':128.0+i/100,'place_latitude':37.0}
 for i in range(1, 7)
]
# Use the fake prompt's module-level response switch to emulate one LLM option.
import __main__
__main__.FAKE_LLM_CONTENT = '{"options":[{"title":"강릉 핵심 일정","theme":"핵심 명소","destination_region":"강원도","days":[{"day":1,"places":[{"place_code":"p1","time_slot":"오전"},{"place_code":"p2","time_slot":"오후"}]}]}]}'
fixed_state = p.State(
 result={'분석결과':{'목적지':'강릉','여행시작일':'2026-12-14','여행종료일':'2026-12-14'}},
 place_candidates=fixed_candidates,
)
fixed_options = asyncio.run(p.planner_generate(fixed_state))['plan_options']
__main__.FAKE_LLM_CONTENT = None
assert len(fixed_options) == 3, f'fixed destination should produce 3 options, got {len(fixed_options)}'
fixed_signatures = [tuple(str(stop['place_code']) for day in option['days'] for stop in day['places']) for option in fixed_options]
assert len(set(fixed_signatures)) == 3, f'fixed-destination options are not distinct: {fixed_signatures}'

# A place selected from the travel list must remain in every generated itinerary.
anchor_state=p.State(
    result={'분석결과':{'목적지':'강릉','여행시작일':'2026-12-14','여행종료일':'2026-12-14'}},
    search_condition={'destination':'강릉'},
    place_candidates=[
        {'place_code':101,'place_title':'선택한 해변','place_region':'강원도','recommendation_source':'USER_SELECTED'},
        {'place_code':102,'place_title':'주변 박물관','place_region':'강원도'},
        {'place_code':103,'place_title':'주변 시장','place_region':'강원도'},
    ],
)
anchor_options=asyncio.run(p.planner_generate(anchor_state))['plan_options']
assert anchor_options
assert all(any(
    str(stop['place_code']) == '101'
    for day in option['days'] for stop in day['places']
) for option in anchor_options)
print('[PASS] user-selected place is retained in itinerary')

# Incomplete ML input is deliberately skipped.
ml=p.planner_ml(p.State(ml_features={'TRAVEL_PURPOSE':None}, ml_input_quality='missing'))
assert ml['ml_status']=='skipped_insufficient_input'
print('[PASS] destination recommendation mode and normalization')
print('[PASS] KMA mid-term region mapping')
print('[PASS] top-three region aggregation')
print('[PASS] region-specific fallback itinerary generation')
print('[PASS] fixed-destination three-option completion when LLM returns one option')
print('[PASS] incomplete ML input skip')

# Adverse weather should request and attach indoor alternatives for the affected region.
original_weather = p._get_kma_forecast
original_indoor = p._search_indoor_alternatives
p._get_kma_forecast = lambda *args, **kwargs: {
    'status':'completed', 'forecast_type':'short_term',
    'forecast':{'1200':{'PTY':'1','POP':'80','TMP':'12'}}
}
p._search_indoor_alternatives = lambda region: [
    {'place_code':'indoor-1','place_title':'지역 박물관','place_region':region,'recommendation_source':'WEATHER_ALTERNATIVE'}
]
weather_state=p.State(
    search_condition={'start_date':'2026-12-14'},
    region_recommendations=[{'region':'강원도'}],
    place_candidates=[{'place_code':'outdoor-1','place_title':'해변','place_region':'강원도','place_longitude':128.0,'place_latitude':37.0}],
)
weather_update=p.planner_weather_handoff(weather_state)
assert weather_update['weather_status']=='completed'
assert len(weather_update['weather_alternatives'])==1
assert any(item['place_code']=='indoor-1' for item in weather_update['place_candidates'])
p._get_kma_forecast=original_weather
p._search_indoor_alternatives=original_indoor
print('[PASS] adverse-weather indoor alternative search and merge')


# Prompt templates must not interpret literal JSON braces as missing variables.
try:
    asyncio.run(p.planner_require_analy(p.State(question={'origin':'서울'})))
except RuntimeError as error:
    assert 'mock model unavailable' in str(error)
except Exception as error:
    raise AssertionError(f'Query Agent prompt format error: {type(error).__name__}: {error}')
else:
    raise AssertionError('Mock model should have stopped the Query Agent call')
additional=p.planner_addtional_query(p.State(result={'확인필요':['여행 인원을 알려주세요.']}))
additional_update=asyncio.run(additional)
assert additional_update['result']['result']['질문']
print('[PASS] Query/additional/planner LLM prompt template braces')
