"""여행지 화면 반환, 여행지 목록 및 상세 조회, TourAPI 연동, Elasticsearch 검색 및 임베딩 관리, 여행지 북마크 관리."""
from pathlib import Path
from fastapi import APIRouter, Request, Query, HTTPException
from fastapi.templating import Jinja2Templates

from config import DATABASE_URL, ELASTIC_ENDPOINT, ES_INDEX, OPENAI_API_KEY, TOUR_API_KEY, KAKAO_MAP_API_KEY

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import create_engine, Session

from openai import OpenAI, OpenAIError

import json

from elasticsearch import Elasticsearch, ApiError, TransportError
es = Elasticsearch(ELASTIC_ENDPOINT)
from elasticsearch import helpers

import requests

from router.admin_router import es_place_update

BASE_DIR = Path(__file__).resolve().parent.parent
# router = APIRouter(tags=['여행지 테스트'])
router = APIRouter(tags=['여행지'])
templates = Jinja2Templates(directory=str(BASE_DIR))

engine = create_engine(DATABASE_URL, echo=False)

def get_session():
    with Session(engine) as session :
        yield session

# JSON 파일 읽어오기
def load_documents(filename):
    print('__file__ : ', __file__) 

    BASE_DIR = Path(__file__).resolve().parent.parent
    DOCUMENT_FILE = BASE_DIR / 'data' / filename 

    result = {}
    try : # 혹시 파일이 없을경우 에러 발생 시 구동이 멈추지 않도록 try,except
        with open(DOCUMENT_FILE, 'r', encoding='UTF-8') as file: 
            # print(file) 

            # json을 dict로 변환해주는 lib
            result = json.load(file)
            # 참고로 dict를 json으로 변환 하려면 json.dump() 사용
    except Exception as e :
        print('open 하다 오류 발생 : ', e)

    return result

def combine_datas():

    # print(load_documents('tourapi_dongcode.json'))
    dongcode = load_documents('tourapi_dongcode.json')
    tourapi_places = load_documents('tourapi_areabasedlist_final.json')

    # print(len(dongcode[0]['response']['body']['items']['item']))
    # print(len(tourapi_places))

    # print('dongcode : ', dongcode)
    # print("dongcode[0]['response'] : ", dongcode[0]['response'])
    # print("dongcode[0]['response']['body']['items']['item'][0] : ", dongcode[0]['response']['body']['items']['item'][0])
    # print("tourapi_places : ", tourapi_places[0])

    dongCodes = []

    for dong in dongcode:
        dongCodes.extend(dong['response']['body']['items']['item'])

    # print(dongCodes)

    # 1. 전체 페이지 개수 예상 (전체 데이터 수 + 보여 줄 개수)
    print(len(tourapi_places) / 15) # 3319.733333333333

    # 2. DB에 넣을 형식으로 변환
    tourapi_places_add_db = []

    for place in tourapi_places :
        # 1. 각 컬럼에 들어갈 값 추출
        place_region = place['regnnm']
        place_title = place['title']
        place_content = ''
        place_image = place['firstimage'].strip()
        place_info = ''
        place_content_id = int(place['contentid'])
        
        place_region_code = place['lDongRegnCd']
        place_sigungu_code = place['lDongSignguCd']
        place_private = 0 # 공개처리
        # place_zipcode = place['zipcode']

        # 2. 빈 문자열 및 자료형 처리  
        place_content_type_id = int(place['contenttypeid'])

        if place_content_type_id == 25 :
            continue

        if place['regnnm'] is None or (place['regnnm'].strip() == "") :
            continue

        if place['addr2'] in place['addr1'] :
            place_address = place['addr1'].strip()
        else : 
            place_address = f"{place['addr1']} {place['addr2']}".strip()

        if place['mapx'].strip() == "" :
            place_longitude = None
        else :
            place_longitude = float(place['mapx'].strip())

        if place['mapy'].strip() == "" :
            place_latitude = None
        else :
            place_latitude = float(place['mapy'].strip())

        place_data = {
            'place_region' : place_region,
            'place_title' : place_title,
            'place_content' : place_content,
            'place_image' : place_image,
            'place_longitude' : place_longitude,
            'place_latitude' : place_latitude,
            'place_info' : place_info,
            'place_content_id' : place_content_id,
            'place_content_type_id' : place_content_type_id,
            'place_region_code' : place_region_code,
            'place_sigungu_code' : place_sigungu_code,
            'place_private' : place_private, 
            # 'place_zipcode' : place_zipcode,
            'place_address' : place_address
        }

        tourapi_places_add_db.append(place_data)

    print(len(tourapi_places))
    print(len(tourapi_places_add_db))

    print(tourapi_places_add_db[:3])
    print('제외된 데이터 수 : ', len(tourapi_places) - len(tourapi_places_add_db))

    checkSet = set()
    for items in tourapi_places_add_db :
        checkSet.add(items['place_content_id'])

    print(len(checkSet))

    print('-'*30)
    for items in tourapi_places_add_db :
        if items['place_content_type_id'] == 25:
            print('여행코스 제외 실패 : ', items['place_title'])

        if items['place_region'] is not None and len(items['place_region']) > 20 :
            print('초과분 : ', sep='')
            print(items['place_region'])

        if items['place_title'] is not None and len(items['place_title']) > 200 :
            print('초과분 : ', sep='')
            print(items['place_title'])

        if items['place_image'] is not None and len(items['place_image']) > 500 :
            print('초과분 : ', sep='')
            print(items['place_image'])

        if items['place_address'] is not None and len(items['place_address']) > 255 :
            print('초과분 : ', sep='')
            print(items['place_address'])

        if items['place_region_code'] is not None and len(items['place_region_code']) > 10 :
            print('초과분 : ', sep='')
            print(items['place_region_code'])

        if items['place_sigungu_code'] is not None and len(items['place_sigungu_code']) > 10 :
            print('초과분 : ', sep='')
            print(items['place_sigungu_code'])

        if items['place_region'] is None or not items['place_region'].strip():
            print(
                items['place_content_type_id'],
                items['place_title'],
                items['place_address']
            )

    return tourapi_places_add_db

def add_datas():

    tourapi_places_add_db = combine_datas()

    print('-'*30)
    print('add_datas : ', tourapi_places_add_db[:3])


    with Session(engine) as session :
        sql_tourapi_add = text('''
            insert into travel_places
            (
                place_region,
                place_title,
                place_content,
                place_image,
                place_longitude,
                place_latitude,
                place_info,
                place_content_id,
                place_content_type_id,
                place_region_code,
                place_sigungu_code,
                place_private,
                place_address
            )
            values (
                :place_region,
                :place_title,
                :place_content,
                :place_image,
                :place_longitude,
                :place_latitude,
                :place_info,
                :place_content_id,
                :place_content_type_id,
                :place_region_code,
                :place_sigungu_code,
                :place_private,
                :place_address
            )
        ''')

        for place_add in tourapi_places_add_db[10:] :
            session.execute(sql_tourapi_add, place_add)

        session.commit()

def es_index():

    actions = es_add_datas()

    if not es.indices.exists(index=ES_INDEX) :
        mappings = {
            'properties' : {
                'place_code' : {'type' : 'integer'},
                'place_region' : {'type' : 'keyword'},
                'place_title' : {'type' : 'text'},
                'place_content' : {'type' : 'text'},
                'place_image' : {
                    'type' : 'keyword',
                    'index' : False
                },
                'place_longitude' : {'type' : 'double'},
                'place_latitude' : {'type' : 'double'},
                'place_location' : {'type' : 'geo_point'},
                'place_info' : {'type' : 'text'},
                'place_content_id' : {'type' : 'integer'},
                'place_content_type_id' : {'type' : 'integer'},
                'place_region_code' : {'type' : 'keyword'},
                'place_sigungu_code' : {'type' : 'keyword'},
                'place_private' : {'type' : 'integer'},
                'place_address' : {'type' : 'text'},
                'embedding' : {
                    'type' : 'dense_vector',
                    'dims' : 768
                },
            }
        }

        es.indices.create(
            index=ES_INDEX,
            mappings=mappings
        )

    success, errors = helpers.bulk(
        es,
        actions,
        stats_only=False,
        raise_on_error=False
    )

    return {
        'msg' : {
            'succ' : success,
            'errors' : errors
        }
    }

def es_add_datas():
    # 1. MariaDB Session 생성
    with Session(engine) as session :

        # 2. travel_places 데이터 SELECT
        sql_travel_places = text('''
            select * from travel_places
            where not (place_title like '%[가상]%')
            and not (place_title = '휴먼교육센터')
        ''')

        # 3. 조회 결과를 딕셔너리 형태로 변환
        travel_places = session.execute(sql_travel_places).mappings().fetchall()
        print(travel_places[:3])

        es_places = []

        for place in travel_places :
            place_data = dict(place)

            # 1. 경도 None 및 0 검사
            if place_data['place_longitude'] is None or place_data['place_longitude'] == 0:
                place_longitude = None
            else :
                place_longitude = float(place_data['place_longitude'])

            # 2. 위도 None 및 0 검사
            if place_data['place_latitude'] is None or place_data['place_latitude'] == 0:
                place_latitude = None
            else :
                place_latitude = float(place_data['place_latitude'])

            # 3. 변환된 위도와 경도를 place_data에 다시 저장
            place_data['place_longitude'] = place_longitude
            place_data['place_latitude'] = place_latitude

            # 4. 두 좌표 중 하나라도 None이라면 
            if (place_data['place_longitude'] is None) or (place_data['place_latitude'] is None) :
                place_data['place_location'] = None
            # 5. 두 좌표가 모두 존재한다면
            else :
                place_data['place_location'] = {
                    'lon' : place_data['place_longitude'],
                    'lat' : place_data['place_latitude']
                }
            # 6. es_places에 append
            es_data = {
                '_index' : ES_INDEX,
                '_id' : place_data['place_code'],
                '_source' : place_data
            }

            es_places.append(es_data)

    print('DB 조회 데이터 수 : ', len(travel_places))
    print('ES 가공 데이터 수 : ', len(es_places))
    print(es_places[:3])

    print(type(es_places[0]['_source']['place_longitude']))
    print(type(es_places[0]['_source']['place_latitude']))

    none_cnt = 0

    for place in es_places:
        if place['_source']['place_location'] is None:
            none_cnt += 1

    print('좌표 누락 데이터 수 : ', none_cnt)

    return es_places

# @router.get('/travel/test/match')
def travel_test_match(keyword: str):
    response = es.search(
        index=ES_INDEX,
        query={
            'match' : {
                'place_title' : {
                    'query' : keyword,
                    'operator' : 'or' # match에 operator로 and 나 or을 사용할 수 있음
                }
            }
        },
        size=10
    )

    return response.body

# @router.get('/travel/test/term')
def travel_test_term(region: str):
    response = es.search(
        index=ES_INDEX,
        query={
            'term' : {
                'place_region' : region
            }
        },
        size=10
    )

    return response.body

# @router.get('/travel/test/filter')
def travel_test_filter(keyword: str):
    response = es.search(
        index=ES_INDEX,
        query={
            'bool' : {
                'filter' : [{
                    'term' : {
                        'place_private' : 0
                    }
                }],
                'must' : [{
                    'match' : {
                        'place_title' : keyword
                    }
                }]
            }
        },
        size=10
    )

    return response.body

# @router.get('/travel/test/distance')
def travel_test_distance(
    longitude: float,
    latitude: float,
    distance: str = '5km'
):
    response = es.search(
        index=ES_INDEX,
        query={
            'bool' : {
                'filter' : [
                    {'term' : { 'place_private' : 0 }},
                    {'geo_distance' : 
                        {'distance' : distance,
                        'place_location' : {
                            'lat' : latitude,
                            'lon' : longitude
                        }
                    }
                }]
            }
        }
    )

    return response.body

# @router.get('/travel/test/nearby')
def travel_test_nearby(
    longitude: float,
    latitude: float,
    distance: str = '5km'
):
    response = es.search(
        index=ES_INDEX,
        query={
            'bool' : {
                'filter' : [
                    {'term' : { 'place_private' : 0 }},
                    {'geo_distance' : 
                        {'distance' : distance,
                        'place_location' : {
                            'lat' : latitude,
                            'lon' : longitude
                        }
                    }
                }]
            }
        },
        sort=[{
            '_geo_distance' : {
                'place_location' : {
                    'lat' : latitude,
                    'lon' : longitude
                },
                'order' : 'asc',
                'unit' : 'km'
            }
        }],
        size=10
    )

    return response.body

# @router.get('/travel/test/combined')
def travel_test_combined(
    keyword: str,
    region: str,
    content_type: int,
    longitude: float,
    latitude: float,
    distance: str = '5km'
):
    response = es.search(
        index=ES_INDEX,
        query={
            'bool' : {
                'must' : [{
                    'match' : {
                        'place_title' : keyword
                    }
                }],
                'filter' : [
                    {'term' : {'place_private' : 0}},
                    {'term' : {'place_region' : region}},
                    {'term' : {'place_content_type_id' : content_type}},
                    {'geo_distance' : {
                        'distance' : distance,
                        'place_location' : {
                            'lat' : latitude,
                            'lon' : longitude
                        }
                    }}
                ]
            }
        },
        sort=[{
            '_geo_distance' : {
                'place_location' : {
                    'lat' : latitude,
                    'lon' : longitude
                },
                'order' : 'asc',
                'unit' : 'km'
            }
        }],
        size=10
    )

    return response.body

def travel_test_embedding():
    client = OpenAI(api_key=OPENAI_API_KEY)

    actions = '제주도 협재해수욕장'

    result = client.embeddings.create(
        model='text-embedding-3-small',
        input=actions,
        encoding_format='float',
        dimensions=768
    )

    vector = [ sort_data.embedding for sort_data in sorted(result.data, key=lambda item : item.index) ]

    print(type(vector))
    print(len(vector[0]))
    print(vector[0][:10])

def travel_embedding_datas():
    # actions = es_add_datas()[:10]
    # print(actions)

    actions = helpers.scan(
        es,
        index=ES_INDEX,
        query={
            'query' : {
                'bool' : {
                    'must_not' : [{
                        'exists' : {
                            'field' : 'embedding'
                        }
                    }]
                }
            }
        },
        size=100
    )

    datas = []

    content_types = {
        12:'관광지', 
        14:'문화시설', 
        15:'축제공연행사', 
        25:'여행코스', 
        28:'레포츠', 
        32:'숙박', 
        38:'쇼핑', 
        39:'음식점'
    }

    # print(content_types)
    # print(content_types.keys())
    # print(content_types[12])

    for items in actions :
        # print('items : ', items)
        # print('items["_source"] : ', items['_source'])
        # for key in content_types.keys() :
        #     if items['_source']['place_content_type_id'] == key :
        #         items['_source']['place_content_type'] = content_types[key]

        place = items['_source']

        type_id = place['place_content_type_id']
        type_name = content_types.get(type_id, '기타')

        datas.append({
            'place_code' : place['place_code'],
            'content' : (
                f'여행지명: {place['place_title'] or ''}\n'
                f'지역: {place['place_region'] or ''}\n'
                f'유형: {type_name}\n'
                f'주소: {place['place_address'] or ''}\n'
                f'소개: {place['place_content'] or ''}\n'
                f'이용정보: {place['place_info'] or ''}\n'
            )
        })

    return datas

def travel_embedding_with_openai(datas):
    client = OpenAI(api_key=OPENAI_API_KEY)

    # datas = travel_embedding_datas()

    contents = [ chunk['content'] for chunk in datas ]

    result = client.embeddings.create(
        model='text-embedding-3-small',
        input=contents,
        encoding_format='float', # 임베딩 결과를 실수 리스트 형태로 반환
        dimensions=768
    )

    for item in result.data:
        # print(item.index)
        # print(len(item.embedding))
        datas[item.index]['embedding'] =  item.embedding

    return datas

def travel_embedding_update(embedding_datas):
    # datas = travel_embedding_with_openai()
    datas = embedding_datas

    actions = []

    for data in datas :

        es_update = {
            '_op_type' : 'update',
            '_index' : ES_INDEX,
            '_id' : data['place_code'],
            'doc': {
                'embedding' : data['embedding']
            }
        }

        actions.append(es_update)

    return actions

# @router.get('/travel/test/vector')
def travel_test_vector(keyword: str):
    client = OpenAI(api_key=OPENAI_API_KEY)

    result = client.embeddings.create(
        model='text-embedding-3-small',
        input=keyword,
        encoding_format='float', # 임베딩 결과를 실수 리스트 형태로 반환
        dimensions=768
    )

    keyword_embedding = result.data[0].embedding

    response = es.search(
        index=ES_INDEX,
        knn={
            'field': 'embedding',
            'query_vector': keyword_embedding,
            'k': 5,
            'num_candidates': 100,
            'filter' : [{
                'term' : {'place_private' : 0}
            }]
        },
        size=5,
        min_score=0.62
    )

    return response.body

# @router.get('/travel/test/embedding/missing')
def travel_test_embedding_missing():

    response = es.search(
        index=ES_INDEX,
        query={
            'bool' : {
                'must_not' : [{
                    'exists' : {
                        'field' : 'embedding'
                    }
                }]
            }
        },
        track_total_hits=True,
        size=5
    )

    return response.body

# @router.get('/travel/test/vector/region')
def travel_test_vector_region(keyword: str, region: str):
    client = OpenAI(api_key=OPENAI_API_KEY)

    result = client.embeddings.create(
        model='text-embedding-3-small',
        input=keyword,
        encoding_format='float', # 임베딩 결과를 실수 리스트 형태로 반환
        dimensions=768
    )

    keyword_embedding = result.data[0].embedding

    response = es.search(
        index=ES_INDEX,
        knn={
            'field': 'embedding',
            'query_vector': keyword_embedding,
            'k': 5,
            'num_candidates': 100,
            'filter' : [
                {'term' : {'place_private' : 0}},
                {'term' : {'place_region' : region}}
            ]
        },
        size=5,
        min_score=0.62
    )

    return response.body

# @router.get('/travel/test/vector/type')
def travel_test_vector_type(keyword: str, content_type: int):
    client = OpenAI(api_key=OPENAI_API_KEY)

    result = client.embeddings.create(
        model='text-embedding-3-small',
        input=keyword,
        encoding_format='float', # 임베딩 결과를 실수 리스트 형태로 반환
        dimensions=768
    )

    keyword_embedding = result.data[0].embedding

    response = es.search(
        index=ES_INDEX,
        knn={
            'field': 'embedding',
            'query_vector': keyword_embedding,
            'k': 5,
            'num_candidates': 100,
            'filter' : [
                {'term' : {'place_private' : 0}},
                {'term' : {'place_content_type_id' : content_type}}
            ]
        },
        size=5,
        min_score=0.62
    )

    return response.body

# @router.get('/travel/test/vector/combined')
def travel_test_vector_combined(
    keyword: str,
    region: str,
    content_type: int
):

    try:
        client = OpenAI(api_key=OPENAI_API_KEY)

        result = client.embeddings.create(
            model='text-embedding-3-small',
            input=keyword,
            encoding_format='float', # 임베딩 결과를 실수 리스트 형태로 반환
            dimensions=768
        )

        keyword_embedding = result.data[0].embedding
    except OpenAIError as e :
        print('오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='여행지 검색 서비스에 일시적인 오류가 발생했습니다. 잠시 후 다시 시도해주세요.'
        )

    response = es.search(
        index=ES_INDEX,
        knn={
            'field': 'embedding',
            'query_vector': keyword_embedding,
            'k': 5,
            'num_candidates': 100,
            'filter' : [
                {'term' : {'place_private' : 0}},
                {'term' : {'place_region' : region}},
                {'term' : {'place_content_type_id' : content_type}}
            ]
        },
        size=5,
        min_score=0.62
    )

    return response.body

# @router.get('/travel/test/hybrid')
def travel_test_hybrid(keyword: str):
    client = OpenAI(api_key=OPENAI_API_KEY)

    result = client.embeddings.create(
        model='text-embedding-3-small',
        input=keyword,
        encoding_format='float', # 임베딩 결과를 실수 리스트 형태로 반환
        dimensions=768
    )

    keyword_embedding = result.data[0].embedding

    response = es.search(
        index=ES_INDEX,
        query={
            'bool' : {
                'must' : [
                    {'match' : {'place_title' : keyword}}
                ],
                'filter' : [
                    {'term' : {'place_private' : 0}}
                ]
            }
        },
        knn={
            'field': 'embedding',
            'query_vector': keyword_embedding,
            'k': 5,
            'num_candidates': 100,
            'filter' : [{
                'term' : {'place_private' : 0}
            }]
        },
        size=5
    )

    return response.body

# @router.get('/travel/test/hybrid/boost')
def travel_test_hybrid_boost(
    keyword: str,
    bm25_boost: float = 1.0,
    knn_boost: float = 1.0
):
    client = OpenAI(api_key=OPENAI_API_KEY)

    result = client.embeddings.create(
        model='text-embedding-3-small',
        input=keyword,
        encoding_format='float', # 임베딩 결과를 실수 리스트 형태로 반환
        dimensions=768
    )

    keyword_embedding = result.data[0].embedding

    response = es.search(
        index=ES_INDEX,
        query={
            'bool' : {
                'must' : [
                    {'match' : {
                        'place_title' : {
                            'query' : keyword,
                            'boost' : bm25_boost
                        }}
                    }
                ],
                'filter' : [
                    {'term' : {'place_private' : 0}}
                ]
            }
        },
        knn={
            'field': 'embedding',
            'query_vector': keyword_embedding,
            'k': 5,
            'num_candidates': 100,
            'boost' : knn_boost,
            'filter' : [{
                'term' : {'place_private' : 0}
            }]
        },
        size=5
    )

    return response.body

# @router.get('/travel/test/hybrid/rrf')
def travel_test_hybrid_rrf(
    keyword: str,
    top_k: int = 5,
    candidate_size: int = 50,
    rank_constant: int = 60
):
    client = OpenAI(api_key=OPENAI_API_KEY)

    result = client.embeddings.create(
        model='text-embedding-3-small',
        input=keyword,
        encoding_format='float', # 임베딩 결과를 실수 리스트 형태로 반환
        dimensions=768
    )

    keyword_embedding = result.data[0].embedding

    response_bm25 = es.search(
        index=ES_INDEX,
        query={
            'bool' : {
                'must' : [
                    {'match' : {'place_title' : {'query' : keyword}}}
                ],
                'filter' : [
                    {'term' : {'place_private' : 0}}
                ]
            }
        },
        size=candidate_size
    )

    response_knn = es.search(
        index=ES_INDEX,
        knn={
            'field': 'embedding',
            'query_vector': keyword_embedding,
            'k': candidate_size,
            'num_candidates': max(candidate_size * 2, 100),
            'filter' : [{
                'term' : {'place_private' : 0}
            }]            
        },
        size=candidate_size
    )

    result_bm25 = []
    result_knn = []

    place_datas = {}

    # for idx, place_codes in enumerate(response_bm25) :
    #     place_code = place_codes['hits']['hits'][idx]['_source']['place_code']
    for item in response_bm25['hits']['hits'] :
        code = item['_source']['place_code']

        place_datas[code] = item['_source']

        result_bm25.append(code)

    for item in response_knn['hits']['hits'] :
        code = item['_source']['place_code']

        place_datas[code] = item['_source']

        result_knn.append(code)

    rrf_score = {}

    for rank, place_code in enumerate(result_bm25, start=1):
        if rrf_score.get(place_code) :
            rrf_score[place_code] += 1 / (rank_constant + rank)
        else :
            rrf_score[place_code] = 1 / (rank_constant + rank)

    for rank, place_code in enumerate(result_knn, start=1):
        if rrf_score.get(place_code) :
            rrf_score[place_code] += 1 / (rank_constant + rank)
        else :
            rrf_score[place_code] = 1 / (rank_constant + rank)

    result = sorted(
        rrf_score.items(),
        key=lambda x: x[1],
        reverse=True
    )

    final_result = []

    for rank, (place_code, score) in enumerate(result[:top_k], start=1):
        if place_code in place_datas :

            data = place_datas[place_code].copy()

            data['rank'] = rank
            data['rrf_score'] = score

            final_result.append(data)

    return {
        'bm25_count': len(result_bm25),
        'knn_count': len(result_knn),
        'rrf_count': len(rrf_score),
        'result': final_result
    }

# @router.get('/travel/test/hybrid/rrf/combined')
def travel_test_hybrid_rrf_combined(
    keyword: str = Query(..., min_length=1, max_length=200),
    region: str | None = None,
    content_type: int | None = None,
    page: int = Query(default=1, ge=1),
    # top_k: int = Query(default=5, ge=1, le=100),
    candidate_size: int = Query(default=50, ge=1, le=200),
    rank_constant: int = Query(default=60, ge=1, le=1000)
):

    result = travel_hybrid_search(
        keyword,
        region,
        content_type,
        page,
        candidate_size,
        rank_constant
    )

    return result

def travel_hybrid_search(
    keyword: str ,
    region: str | None = None,
    content_type: int | None = None,
    page: int = 1,
    candidate_size: int = 50,
    rank_constant: int = 60,
    sort: str = 'default',
    district: str | None = None
):
    # 1. page_size = 15
    page_size = 15

    # 1. 허용할 정렬값 리스트 선언
    # - default : 기본순
    # - name : 이름순
    # - popular : 인기순
    sort_list = ['default', 'name', 'popular']

    # 2. 정렬값 정제
    # - strip()을 활용한 앞뒤 공백 제거
    sort = sort.strip()

    # 3. 정렬값 유효성 검증
    # - 허용하지 않는 정렬값인 경우 HTTP 400 예외 처리
    if sort not in sort_list :
        raise HTTPException(
            status_code=400,
            detail='정렬 조건을 정확히 입력해주세요.'
        )

    # 2. content_types 딕셔너리
    content_types = {
        12:'관광지', 
        14:'문화시설', 
        15:'축제공연행사', 
        28:'레포츠', 
        32:'숙박', 
        38:'쇼핑', 
        39:'음식점'
    }

    # 3. 검색어 정제 및 검증
    keyword = keyword.strip()

    if keyword == "":
        raise HTTPException(
            status_code=400,
            detail="검색어를 입력해주세요."
        )

    if len(keyword) > 200 :
        raise HTTPException(
            status_code=400,
            detail="검색어는 200자 이하로 입력해주세요."
        )

    if page < 1 :
        raise HTTPException(
            status_code=400,
            detail="페이지는 1 이상이어야 합니다."
        )

    if candidate_size < 1 or candidate_size > 200 :
        raise HTTPException(
            status_code=400,
            detail="후보군 개수는 1~200 사이여야 합니다."
        )

    if rank_constant < 1 or rank_constant > 1000 :
        raise HTTPException(
            status_code=400,
            detail="RRF 상수는 1~1000 사이여야 합니다."
        )

    filters = [
        {'term' : {'place_private' : 0}}
    ]

    # 4. 지역 및 관광 유형 필터
    if region is not None :
        region = region.strip()

        if region == "" or region == "전체" :
            region = None
        else :
            filters.append({
                'term' : {'place_region' : region}
            })

    if content_type is None or content_type == 0 :
        content_type = None
    elif content_type is not None and content_type in content_types :
        filters.append({
            'term' : {'place_content_type_id' : content_type}
        })
    else :
        raise HTTPException(
            status_code=400,
            detail="관광 유형을 정확히 입력해주세요."
        )

    # 시군구코드 전처리
    # 1. district가 None이 아닌 경우
    # 2. strip()을 활용한 공백 제거
    # 3. 빈 문자열 또는 '전체'인 경우 None으로 변경
    if district is not None :
        district = district.strip()

        if district == '' or district == '전체' :
            district = None

    # 지역 및 시군구 선택 조건 검증
    # 1. district가 None이 아닌 경우
    # 2. region이 None인 경우 HTTPException 400 발생
    # 3. detail : 지역이 선택되지 않았습니다.
    if district is not None :
        if region is None :
            raise HTTPException(
                status_code=400,
                detail='지역이 선택되지 않았습니다.'
            )

    # 시군구 필터 조건 추가
    # 1. district가 None이 아닌 경우
    # 2. filters.append() 활용
    # 3. term 검색 조건 구성
    # 4. place_sigungu_code에 district 값 전달
    if district is not None :
        filters.append({
            'term' : {'place_sigungu_code' : district}
        })

    # 5. OpenAI 임베딩 생성
    try:
        client = OpenAI(api_key=OPENAI_API_KEY)

        result = client.embeddings.create(
            model='text-embedding-3-small',
            input=keyword,
            encoding_format='float', # 임베딩 결과를 실수 리스트 형태로 반환
            dimensions=768
        )

        keyword_embedding = result.data[0].embedding
    except OpenAIError as e :
        print('[OpenAI] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='여행지 검색 서비스에 일시적인 오류가 발생했습니다. 잠시 후 다시 시도해주세요.'
        )

    # 6. BM25 검색
    try:
        response_bm25 = es.search(
            index=ES_INDEX,
            query={
                'bool' : {
                    'must' : [
                        {'match' : {'place_title' : {'query' : keyword}}}
                    ],
                    'filter' : filters
                }
            },
            size=candidate_size
        )

        # 7. KNN 검색
        response_knn = es.search(
            index=ES_INDEX,
            knn={
                'field': 'embedding',
                'query_vector': keyword_embedding,
                'k': candidate_size,
                'num_candidates': max(candidate_size * 2, 100),
                'filter' : filters        
            },
            size=candidate_size
        )
    except (ApiError, TransportError) as e:
        print('[Elasticsearch] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='여행지 검색 서비스에 일시적인 오류가 발생했습니다. 잠시 후 다시 시도해주세요.'
        )

    result_bm25 = []
    result_knn = []

    place_datas = {}

    # 8. 검색 결과 통합
    # for idx, place_codes in enumerate(response_bm25) :
    #     place_code = place_codes['hits']['hits'][idx]['_source']['place_code']
    for item in response_bm25['hits']['hits'] :
        code = item['_source']['place_code']

        place_datas[code] = item['_source']

        result_bm25.append(code)

    for item in response_knn['hits']['hits'] :
        code = item['_source']['place_code']

        place_datas[code] = item['_source']

        result_knn.append(code)

    rrf_score = {}

    # 9. RRF 계산 및 정렬
    for rank, place_code in enumerate(result_bm25, start=1):
        if rrf_score.get(place_code) :
            rrf_score[place_code] += 1 / (rank_constant + rank)
        else :
            rrf_score[place_code] = 1 / (rank_constant + rank)

    for rank, place_code in enumerate(result_knn, start=1):
        if rrf_score.get(place_code) :
            rrf_score[place_code] += 1 / (rank_constant + rank)
        else :
            rrf_score[place_code] = 1 / (rank_constant + rank)

    result = sorted(
        rrf_score.items(),
        key=lambda x: x[1],
        reverse=True
    )

    # 10. MariaDB 실제 공개 상태 검증
    place_codes = []

    for place_code, score in result:
        place_codes.append(place_code)

    bookmark_counts = {}

    if sort == 'popular' :
        sql_bookmark_count = text('''
            select count(travel_bookmark_code) as bookmark_count
            from travel_bookmarks
            where place_code = :place_code
        ''')

    sql_public = text('''
        select place_code
        from travel_places
        where place_private = 0
        and place_code = :place_code
    ''')

    public_codes = []

    try :
        with Session(engine) as session :
            for place_code in place_codes :
                public_check = session.execute(sql_public, {
                    'place_code' : place_code
                }).mappings().fetchone()

                if public_check is not None :
                    public_codes.append(public_check['place_code'])

                    if sort == 'popular' :
                        bookmark_count = session.execute(sql_bookmark_count, {
                            'place_code' : place_code
                        }).mappings().fetchone()

                        bookmark_counts[place_code] = bookmark_count['bookmark_count']
                        
    except SQLAlchemyError as e :
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='여행지 검색 서비스에 일시적인 오류가 발생했습니다. 잠시 후 다시 시도해주세요.'
        )

    # MariaDB 공개 여행지만 최종 검색 후보군에 포함
    filtered_result = []

    for place_code, score in result :
        if place_code in public_codes :
            filtered_result.append((place_code, score))

    # 정렬 조건에 따른 검색 결과 재정렬
    # 1. 이름순 정렬 조건 확인
    # - sort 값이 name인 경우
    if sort == 'name' :
        # 2. filtered_result 정렬
        # - sorted() 활용
        # - lambda 활용
        # - place_datas에서 여행지명 추출
        # - 여행지명 오름차순
        # - 여행지명이 동일한 경우 여행지코드 오름차순
        # - 정렬 결과를 filtered_result에 다시 저장
        filtered_result = sorted(
            filtered_result,
            key=lambda x: (place_datas[x[0]]['place_title'], x[0]),
            reverse=False
        )
    # 2. 인기순 정렬 조건 확인
    # - sort 값이 popular인 경우
    elif sort == 'popular' :
        # 1. filtered_result 정렬
        # - sorted() 활용
        # - lambda 활용
        # - bookmark_counts에서 북마크 개수 추출
        # - 북마크 개수 내림차순
        # - 북마크 개수가 동일한 경우 여행지코드 오름차순
        # - 정렬 결과를 filtered_result에 다시 저장
        filtered_result = sorted(
            filtered_result,
            key=lambda x: (-bookmark_counts[x[0]], x[0]),
            reverse=False
        )

    # 11. 페이지네이션 계산
    # page = 2
    # page_size = 10
    # total_count = len(rrf_score)
    total_count = len(filtered_result)

    # 전체 페이지 수 계산

    total_pages = total_count // page_size

    if (total_count % page_size) != 0 :
        total_pages += 1

    # 슬라이싱 시작 위치 계산
    start_idx = page_size * (page - 1)

    # 슬라이싱 종료 위치 계산
    end_idx = start_idx + page_size

    # 12. final_result 생성
    final_result = []

    # for rank, (place_code, score) in enumerate(result[start_idx:end_idx], start=start_idx + 1):
    for rank, (place_code, score) in enumerate(filtered_result[start_idx:end_idx], start=start_idx + 1):
        if place_code in place_datas :

            data = place_datas[place_code].copy()

            data['rank'] = rank
            data['rrf_score'] = score

            final_result.append(data)


    # 13. return 딕셔너리
    return {
        'keyword': keyword,
        'filters': filters,
        'bm25_count': len(result_bm25),
        'knn_count': len(result_knn),
        'rrf_count': len(rrf_score),
        'filtered_count' : len(filtered_result),
        'result': final_result,
        'page' : page,
        'page_size' : page_size,
        'total_count' : total_count,
        'total_pages' : total_pages
    }

def get_travel_districts(region: str):

    # 1. 지역명 검증 및 전처리
    # - strip() 활용
    # - 빈 문자열 또는 전체인 경우 빈 리스트 반환
    region = region.strip()

    if region== '' or region == '전체' :
        return []

    # 2. 지역코드 JSON 파일 읽어오기
    # - load_documents() 활용
    # - tourapi_dongcode.json
    dongcode = load_documents('tourapi_dongcode.json')

    # 3. JSON 데이터 검증
    # - isinstance() 활용
    # - 리스트가 아니거나 비어있을 경우 HTTPException 503 발생
    if not isinstance(dongcode, list) or len(dongcode) == 0 :
        raise HTTPException(
            status_code=503,
            detail='지역코드 정보를 불러오는 중 오류가 발생했습니다.'
        )

    # 4. 전체 지역코드 데이터를 하나의 리스트로 구성
    # - 기존 combine_datas() 코드 활용
    # - dongCodes 리스트 선언
    # - for문 및 extend() 활용
    dongCodes = []

    for dong in dongcode:
        dongCodes.extend(dong['response']['body']['items']['item'])

    # 5. 선택된 지역의 시군구 데이터 추출
    # - districts 리스트 선언
    # - dongCodes 반복문 작성
    # - lDongRegnNm과 region 비교
    # - 일치하는 데이터를 districts에 추가
    districts = []

    for dongCode in dongCodes :
        if dongCode['lDongRegnNm'] == region :
             districts.append(dongCode)

    # 6. 실제 여행지가 존재하는 시군구코드 조회 SQL 작성
    # - text() 활용
    # - distinct 활용
    # - 지역명 조건
    # - 공개 여행지 조건
    # - NULL 및 빈 문자열 제외
    # - 가상 여행지 및 휴먼교육센터 제외
    sql_sigungu = text('''
        select distinct place_sigungu_code
        from travel_places
        where place_region = :region
        and place_private = 0
        and place_sigungu_code is not null 
        and place_sigungu_code != ''
        and place_title not like '%[가상]%'
        and place_title not like '휴먼교육센터'
    ''')

    # 7. MariaDB 시군구코드 조회
    # - try 블록 작성
    # - Session(engine) 생성
    # - session.execute() 활용
    # - region 매개변수 전달
    # - mappings().fetchall() 활용
    # - 조회 결과를 district_codes에 저장
    try:
        with Session(engine) as session :
            district_codes = session.execute(sql_sigungu, {
                'region' : region
            }).mappings().fetchall()

    # 8. MariaDB 예외 처리
    # - SQLAlchemyError 활용
    # - 오류 로그 출력
    # - HTTPException 503 발생
    except SQLAlchemyError as e :
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='데이터베이스 조회에서 오류가 발생했습니다.'
        )

    # 9. MariaDB 조회 결과에서 시군구코드만 추출
    # - valid_codes 리스트 선언
    # - district_codes 반복문 작성
    # - place_sigungu_code 추출
    # - append() 활용
    valid_codes = []

    for district_code in district_codes :
        valid_codes.append(district_code['place_sigungu_code'])

    # 10. 실제 여행지가 존재하는 시군구 데이터 추출
    # - filtered_districts 리스트 선언
    # - districts 반복문 작성
    # - lDongSignguCd가 valid_codes에 존재하는지 확인
    # - in 연산자 활용
    # - 일치하는 딕셔너리 전체를 filtered_districts에 추가
    filtered_districts = []

    for district in districts :
        if district['lDongSignguCd'] in valid_codes :
            filtered_districts.append(district)

    # 11. 최종 시군구 목록 구성
    # - final_districts 리스트 선언
    # - filtered_districts 반복문 작성
    # - 새로운 딕셔너리 구성
    #   district_code : lDongSignguCd
    #   district_name : lDongSignguNm
    # - append() 활용
    final_districts = []

    for filtered_district in filtered_districts :
        final_districts.append({
            'district_code' : filtered_district['lDongSignguCd'],
            'district_name' : filtered_district['lDongSignguNm']
        })

    # 12. 시군구명 기준 오름차순 정렬
    # - sorted() 활용
    # - lambda 활용
    # - district_name 기준
    # - reverse=False
    result = sorted(
        final_districts,
        key=lambda x : x['district_name'],
        reverse=False
    )

    # 13. 최종 시군구 목록 반환
    # - return 활용
    return result

def get_travel_list(
    keyword: str | None = None,
    region: str | None = None,
    content_type: int | None = None,
    page: int = 1,
    sort: str = 'default',
    district: str | None = None
):

    page_size = 15

    # 1. 허용할 정렬값 리스트 선언
    # - default : 기본순
    # - name : 이름순
    # - popular : 인기순
    sort_list = ['default', 'name', 'popular']

    # 2. 정렬값 정제
    # - strip()을 활용한 앞뒤 공백 제거
    sort = sort.strip()

    # 3. 정렬값 유효성 검증
    # - 허용할 정렬값 리스트에 sort가 존재하는지 확인
    # - 존재하지 않는 경우 HTTPException 발생
    # - status_code : 400
    # - detail : 정렬 조건을 정확히 입력해주세요.
    if sort not in sort_list :
        raise HTTPException(
            status_code=400,
            detail='정렬 조건을 정확히 입력해주세요.'
        )
    
    # 시군구코드 전처리
    # 1. district가 None이 아닌 경우
    # 2. strip()을 활용하여 공백 제거
    # 3. 빈 문자열 또는 '전체'인 경우 None으로 변경
    if district is not None :
        district = district.strip()

        if district == '' or district == '전체' :
            district = None

    # 지역 및 시군구 선택 조건 검증

    # 1. district가 None이 아닌 경우에만 검증
    if district is not None :
        # 2. region 선택 여부 검증
        # - None, 빈 문자열, '전체' 확인
        # - 지역이 선택되지 않았다면 HTTPException 400 발생
        if region is None or region.strip() == '' or region.strip() == '전체' :
            raise HTTPException(
                status_code=400,
                detail='지역이 선택되지 않았습니다.'
            )

        # 3. 선택한 지역의 시군구 목록 조회
        # - get_travel_districts(region) 활용
        # - 조회 결과를 districts에 저장
        districts = get_travel_districts(region)

        # 4. 유효한 시군구코드 목록 구성
        # - valid_codes 리스트 선언
        # - districts 반복문 작성
        # - district_code 추출
        # - append() 활용
        valid_codes = []

        for district_data in districts :
            valid_codes.append(district_data['district_code'])

        # 5. 선택한 시군구코드 검증
        # - district가 valid_codes에 존재하지 않는 경우
        # - not in 연산자 활용
        # - HTTPException 400 발생
        if district not in valid_codes :
            raise HTTPException(
                status_code=400,
                detail='검증되지 않은 시군구 코드입니다.'
            )

    if keyword is not None :
        keyword = keyword.strip()

        if keyword == "" :
            keyword = None
        else :

            result = travel_hybrid_search(
                keyword,
                region,
                content_type,
                page,
                sort=sort,
                district=district
            )

            return {
                'result' : result['result'],
                'page' : result['page'],
                'page_size' : result['page_size'],
                'total_count' : result['total_count'],
                'total_pages' : result['total_pages']
            }

    try:
        with Session(engine) as session :

            content_types = {
                12:'관광지', 
                14:'문화시설', 
                15:'축제공연행사', 
                28:'레포츠', 
                32:'숙박', 
                38:'쇼핑', 
                39:'음식점'
            }

            place_page_view = (page * page_size) - page_size

            where_sql = "where place_private = 0"

            params = {}

            if region is not None :
                region = region.strip()

                if region == "" or region == "전체":
                    region = None
                else :
                    where_sql += " and (place_region = :region)"
                    params['region'] = region

            if content_type is None or content_type == 0 :
                content_type = None
            elif content_type in content_types:
                where_sql += " and (place_content_type_id = :content_type)"
                params['content_type'] = content_type
            else :
                raise HTTPException(
                    status_code=400,
                    detail="관광 유형을 정확히 입력해주세요."
                )

            # 시군구 필터 조건 추가
            # 1. district가 None이 아닌 경우
            # 2. where_sql에 시군구코드 비교 조건 추가
            #    - place_sigungu_code
            #    - 바인딩 매개변수 :district 활용
            # 3. 기존 SQL 매개변수 딕셔너리에 district 추가
            if district is not None :
                where_sql += " and (place_sigungu_code = :district)"
                params['district'] = district

            # 정렬 조건 설정
            # 1. 기본순 정렬 조건 변수 선언
            order_sql = 'tp.place_code asc'
            join_sql = ''

            # 2. 이름순 정렬 조건 확인
            if sort == 'name' :
                order_sql = 'tp.place_title asc, tp.place_code asc'
            # 3. 인기순 정렬 조건 확인
            # - sort 값이 popular인 경우
            elif sort == 'popular' :
                # 3-1. 여행지별 북마크 개수 집계 및 JOIN
                join_sql = '''
                    left join (
                        select
                            place_code,
                            count(travel_bookmark_code) as bookmark_count
                        from travel_bookmarks
                        group by
                            place_code
                    ) as tb on (tp.place_code = tb.place_code)
                '''

                # 3-2. 인기순 정렬 조건 설정
                # - 북마크가 없는 경우 0으로 처리
                # - 북마크 개수 내림차순
                # - 여행지코드 오름차순
                order_sql = 'ifnull(tb.bookmark_count, 0) desc, tp.place_code asc'

            sql_travel_places = text(f'''
                select tp.* 
                from travel_places as tp
                {join_sql}
                {where_sql}
                and place_title not like '%[가상]%'
                and place_title not like '휴먼교육센터'
                order by {order_sql}
                limit :place_page_view, :page_size
            ''')

            sql_travel_pages = text(f'''
                select count(*) as travelPage 
                from travel_places
                {where_sql}
                and place_title not like '%[가상]%'
                and place_title not like '휴먼교육센터'                
            ''')
            
            travel_pages = session.execute(sql_travel_pages, params).mappings().fetchone()

            if travel_pages is None :
                total_count = 0
            else :
                total_count = travel_pages['travelPage']

            # 전체 페이지 수 계산
            total_pages = total_count // page_size

            if (total_count % page_size) != 0 :
                total_pages += 1

            list_params = params.copy()

            list_params['place_page_view'] = place_page_view
            list_params['page_size'] = page_size

            travel_places = session.execute(sql_travel_places, list_params).mappings().fetchall()

            result = [ dict(item) for item in travel_places ]

            return {
                'result' : result,
                'page' : page,
                'page_size' : page_size,
                'total_count' : total_count,
                'total_pages' : total_pages
            }
    except SQLAlchemyError as e :
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='여행지 검색 서비스에 일시적인 오류가 발생했습니다. 잠시 후 다시 시도해주세요.'
        )

def get_tour_common(content_id: int) :

    BASE_URL = 'https://apis.data.go.kr/B551011/KorService2'

    END_POINT = 'detailCommon2'

    MOBILE_OS = 'ETC'
    MOBILE_APP = 'FLOWER_TEAM'
    GET_TYPE = 'json'
    CONTENT_ID = content_id
    NUM_OF_ROWS = 1
    PAGE_NO = 1
    API_KEY = TOUR_API_KEY

    params = {
        'MobileOS' : MOBILE_OS,
        'MobileApp' : MOBILE_APP,
        '_type' : GET_TYPE,
        'contentId' : CONTENT_ID,
        'numOfRows' : NUM_OF_ROWS,
        'pageNo' : PAGE_NO,
        'serviceKey' : API_KEY
    }

    try :
        with requests.Session() as session:
            request = session.get(
                f'{BASE_URL}/{END_POINT}',
                params=params,
                timeout=30
            )

            request.raise_for_status()
            response = request.json()['response']

            resultCode = response['header']['resultCode']

            if resultCode != '0000' :
                raise HTTPException(
                    status_code=503,
                    detail='TourAPI 조회에 오류가 발생하였습니다. 잠시 후 다시 시도해주세요.'
                )
            
            totalCount = response['body']['totalCount']

            if totalCount == 0 :
                return ''

            result =  response['body']['items']['item'][0]
            overview = result.get('overview') or ''

            return overview

    except requests.exceptions.RequestException as e :
        print('[API요청] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='TourAPI 요청 중 오류가 발생했습니다. 잠시 후 다시 시도해주세요.'
        )
    except (KeyError, TypeError, IndexError) as e :
        print('[API요청] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='TourAPI 응답 데이터를 처리하는 중 오류가 발생했습니다. 잠시 후 다시 시도해주세요.'
        )

def get_tour_intro(
    content_id: int,
    content_type_id: int
):

    BASE_URL = 'https://apis.data.go.kr/B551011/KorService2'

    END_POINT = 'detailIntro2'

    MOBILE_OS = 'ETC'
    MOBILE_APP = 'FLOWER_TEAM'
    GET_TYPE = 'json'
    CONTENT_ID = content_id
    CONTENT_TYPE_ID = content_type_id
    NUM_OF_ROWS = 1
    PAGE_NO = 1
    API_KEY = TOUR_API_KEY

    params = {
        'MobileOS' : MOBILE_OS,
        'MobileApp' : MOBILE_APP,
        '_type' : GET_TYPE,
        'contentId' : CONTENT_ID,
        'contentTypeId' : CONTENT_TYPE_ID,
        'numOfRows' : NUM_OF_ROWS,
        'pageNo' : PAGE_NO,
        'serviceKey' : API_KEY
    }

    try :
        with requests.Session() as session:
            request = session.get(
                f'{BASE_URL}/{END_POINT}',
                params=params,
                timeout=30
            )

            request.raise_for_status()
            response = request.json()['response']

            resultCode = response['header']['resultCode']

            if resultCode != '0000' :
                raise HTTPException(
                    status_code=503,
                    detail='TourAPI 조회에 오류가 발생하였습니다. 잠시 후 다시 시도해주세요.'
                )
            
            totalCount = response['body']['totalCount']

            if totalCount == 0 :
                return {}

            result =  response['body']['items']['item'][0]

            return result

    except requests.exceptions.RequestException as e :
        print('[API요청] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='TourAPI 요청 중 오류가 발생했습니다. 잠시 후 다시 시도해주세요.'
        )    
    except (KeyError, TypeError, IndexError) as e :
        print('[API요청] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='TourAPI 응답 데이터를 처리하는 중 오류가 발생했습니다. 잠시 후 다시 시도해주세요.'
        )

def format_tour_intro(
    content_type_id:int,
    intro_data: dict
):

    # 1. 관광지 유형별 매핑 딕셔너리 선언
    intro_fields = {
        # 12. 관광지
        12: {
            'infocenter': '문의처',
            'opendate': '개장일',
            'restdate': '휴무일',
            'expguide': '체험 안내',
            'expagerange': '체험 가능 연령',
            'accomcount': '수용 인원',
            'useseason': '이용 시기',
            'usetime': '이용시간',
            'parking': '주차시설',
            'chkbabycarriage': '유모차 대여',
            'chkpet': '반려동물 동반'
        },

        # 14. 문화시설
        14: {
            'scale': '시설 규모',
            'usefee': '이용요금',
            'discountinfo': '할인정보',
            'spendtime': '관람 소요시간',
            'parkingfee': '주차요금',
            'infocenterculture': '문의처',
            'accomcountculture': '수용 인원',
            'usetimeculture': '이용시간',
            'restdateculture': '휴무일',
            'parkingculture': '주차시설',
            'chkbabycarriageculture': '유모차 대여',
            'chkpetculture': '반려동물 동반'
        },

        # 15. 축제·공연·행사
        15: {
            'sponsor1': '주최자',
            'sponsor1tel': '주최자 연락처',
            'sponsor2': '주관사',
            'sponsor2tel': '주관사 연락처',
            'eventstartdate': '행사 시작일',
            'eventenddate': '행사 종료일',
            'playtime': '행사시간',
            'eventplace': '행사 장소',
            'eventhomepage': '홈페이지',
            'agelimit': '관람 가능 연령',
            'bookingplace': '예매처',
            'subevent': '부대행사',
            'program': '행사 프로그램',
            'usetimefestival': '이용요금',
            'discountinfofestival': '할인정보',
            'spendtimefestival': '관람 소요시간'
        },

        # 28. 레포츠
        28: {
            'openperiod': '개장 기간',
            'reservation': '예약 안내',
            'infocenterleports': '문의처',
            'scaleleports': '시설 규모',
            'accomcountleports': '수용 인원',
            'restdateleports': '휴무일',
            'usetimeleports': '이용시간',
            'usefeeleports': '이용요금',
            'expagerangeleports': '체험 가능 연령',
            'parkingleports': '주차시설',
            'parkingfeeleports': '주차요금',
            'chkbabycarriageleports': '유모차 대여',
            'chkpetleports': '반려동물 동반'
        },

        # 32. 숙박
        32: {
            'roomcount': '객실 수',
            'roomtype': '객실 유형',
            'refundregulation': '환불 규정',
            'checkintime': '체크인',
            'checkouttime': '체크아웃',
            'chkcooking': '객실 내 취사',
            'subfacility': '부대시설',
            'foodplace': '식음료 시설',
            'reservationurl': '예약 홈페이지',
            'pickup': '픽업 서비스',
            'infocenterlodging': '문의처',
            'parkinglodging': '주차시설',
            'reservationlodging': '예약 안내',
            'scalelodging': '시설 규모',
            'accomcountlodging': '수용 인원',
            'barbecue': '바비큐 시설'
        },

        # 38. 쇼핑
        38: {
            'saleitem': '판매 품목',
            'saleitemcost': '판매 가격',
            'fairday': '장서는 날',
            'opendateshopping': '개장일',
            'shopguide': '매장 안내',
            'culturecenter': '문화센터',
            'restroom': '화장실',
            'infocentershopping': '문의처',
            'scaleshopping': '시설 규모',
            'restdateshopping': '휴무일',
            'parkingshopping': '주차시설',
            'chkbabycarriageshopping': '유모차 대여',
            'chkpetshopping': '반려동물 동반',
            'chkcreditcardshopping': '신용카드 사용',
            'opentime': '영업시간'
        },

        # 39. 음식점
        39: {
            'seat': '좌석 수',
            'firstmenu': '대표 메뉴',
            'treatmenu': '취급 메뉴',
            'smoking': '흡연 여부',
            'packing': '포장 가능 여부',
            'infocenterfood': '문의처',
            'scalefood': '시설 규모',
            'parkingfood': '주차시설',
            'opendatefood': '개업일',
            'opentimefood': '영업시간',
            'restdatefood': '휴무일',
            'discountinfofood': '할인정보',
            'chkcreditcardfood': '신용카드 사용',
            'reservationfood': '예약 안내'
        }
    }

    # 2. content_type_id에 해당하는 매핑 딕셔너리 추출
    mapping_dict = intro_fields.get(content_type_id, {})

    # 3. 가공된 데이터를 저장할 빈 딕셔너리 선언
    format_dict = {}

    # 4. 매핑 딕셔너리를 반복문으로 순회
    for mapping in mapping_dict :
        # 4-1. 원본 API 데이터에서 영문 key에 해당하는 값 추출
        format_data = intro_data.get(mapping)

        # 4-2. 값이 None 또는 빈 문자열인지 확인
        if format_data is None or format_data == '' :
            continue

        # 4-3. 값이 존재하면 한글 항목명을 key로 사용하여
        #      가공된 딕셔너리에 추가
        format_dict[mapping_dict[mapping]] = format_data

    # 5. 가공된 딕셔너리 반환
    return format_dict

def save_tour_detail(
    place_code:int,
    common_data: str,
    format_data: dict
) :

    # 1. format_data를 JSON 문자열로 변환
    trans_data = json.dumps(format_data, ensure_ascii=False)

    # 2. try 블록 및 MariaDB Session 생성
    try:
        with Session(engine) as session :
            # 3. UPDATE SQL문 작성
            # - place_content 변경
            # - place_info 변경
            # - place_detail_synced = 1
            # - place_code 조건
            # - place_private = 0 조건
            # - place_detail_synced = 0 조건

            sql_update = text('''
                update travel_places
                set 
                    place_content = :common_data, 
                    place_info = :trans_data,
                    place_detail_synced = 1
                where place_code = :place_code
                and place_private = 0
                and place_detail_synced = 0
            ''')

            # 4. session.execute() 실행
            session.execute(sql_update, {
                'common_data' : common_data,
                'trans_data' : trans_data,
                'place_code' : place_code
            })

            # 5. session.commit() 실행
            session.commit()

    # 6. SQLAlchemyError 예외 처리
    # - 오류 출력
    # - HTTPException 503 발생
    except SQLAlchemyError as e :
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='여행 정보 업데이트 중 오류가 발생했습니다. 다시 시도해주세요.'
        )

    # 7. Elasticsearch 여행지 정보 동기화
        # - MariaDB에 저장된 최신 여행지 정보 활용
    try :
        es_place_update(place_code)

    # 8. OpenAI 예외 처리
    # - OpenAIError 활용
    # - 오류 로그 출력
    except OpenAIError as e :
        print('[OpenAI] 오류가 발생했습니다 : ', type(e).__name__)

    # 9. Elasticsearch 예외 처리
    # - ApiError, TransportError 활용
    # - 오류 로그 출력
    except (ApiError, TransportError) as e :
        print('[Elasticsearch] 오류가 발생했습니다 : ', type(e).__name__)

    # 10. MariaDB 조회 예외 처리
    # - SQLAlchemyError 
    except SQLAlchemyError as e :
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)

def sync_existing_tour_details():

    # 1. 동기화 대상 여행지 조회 SQL 작성
    # - 방금 DBeaver에서 검증한 SQL문 활용
    # - text() 활용
    sql_synced = text('''
        select 
            place_code, place_title, place_detail_synced
        from travel_places
        where place_detail_synced = 1
        and place_private = 0
        and place_title not like '%[가상]%'
        and place_title not like '휴먼교육센터'
        order by place_code
    ''')

    # 2. MariaDB 조회
    # - try 블록 작성
    # - Session(engine) 생성
    # - session.execute() 활용
    # - mappings().fetchall() 활용
    # - 조회 결과를 travel_places에 저장
    try :
        with Session(engine) as session :
            travel_places = session.execute(sql_synced).mappings().fetchall()
    # 3. MariaDB 예외 처리
    # - SQLAlchemyError 활용
    # - 오류 로그 출력
    # - 함수 실행 종료
    except SQLAlchemyError as e :
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        return

    # 4. 조회된 여행지 개수 출력
    # - len() 활용
    print('조회된 여행지 개수 : ', len(travel_places))

    # 5. 동기화 성공 및 실패 건수 변수 선언
    # - success_count = 0
    # - fail_count = 0
    success_count = 0
    fail_count = 0

    # 6. 조회된 여행지 반복문 작성
    # - travel_places 활용
    for place in travel_places :

        # 6-1. 여행지코드 추출
        # - place_code
        place_code = place['place_code']

        # 6-2. try 블록 작성
        # - es_place_update() 호출
        # - 반환값을 response에 저장
        try :
            response = es_place_update(place_code)

        # 6-3. 동기화 결과 확인
        # - None 또는 skipped 여부 확인
        # - 성공 또는 실패 건수 증가
            if response is not None and response['result'] in ['created', 'updated'] :
                success_count += 1
            else :
                fail_count += 1

        # 6-4. OpenAI 예외 처리
        # - OpenAIError 활용
        # - 오류 로그 출력
        # - 실패 건수 증가
        except OpenAIError as e :
            print('[OpenAI] 오류가 발생했습니다 : ', place_code, type(e).__name__)
            fail_count += 1

        # 6-5. Elasticsearch 예외 처리
        # - ApiError, TransportError 활용
        # - 오류 로그 출력
        # - 실패 건수 증가
        except (ApiError, TransportError) as e :
            print('[Elasticsearch] 오류가 발생했습니다 : ', type(e).__name__)
            fail_count += 1

        # 6-6. MariaDB 조회 예외 처리
        # - SQLAlchemyError 활용
        # - 오류 로그 출력
        # - 실패 건수 증가
        except SQLAlchemyError as e :
            print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
            fail_count += 1

    # 7. 최종 동기화 결과 출력
    # - 전체 대상 건수
    # - 성공 건수
    # - 실패 건수
    print('전체 대상 건수 : ', len(travel_places))
    print('성공 건수 : ', success_count)
    print('실패 건수 : ', fail_count)

def parse_travel_info(place_info:str | None) :
    # 1. place_info가 None 또는 빈 문자열이면
    #    빈 딕셔너리 반환
    if place_info is None or place_info == '' :
        return {}

    # 2. try 블록 작성
    try :
        # 3. json.loads()를 사용하여 데이터 변환
        trans_data = json.loads(place_info)

        # 4. 변환된 데이터가 딕셔너리인지 확인
        #    딕셔너리라면 반환
        if isinstance(trans_data, dict) :
            return trans_data

    # 5. JSONDecodeError 예외 처리
    except json.JSONDecodeError as e :
        pass

    # 6. 일반 문자열인 경우
    #    '이용 안내'를 key로 하는 딕셔너리 반환
    return {
        '이용 안내' : place_info
    } 

# @router.get('/travel/test/detail')
def test_tour_detail():
    content_id = 2805408
    content_type_id = 39

    common_data = get_tour_common(content_id)
    intro_data = get_tour_intro(content_id, content_type_id)
    format_data = format_tour_intro(content_type_id, intro_data)

    result = {
        'place_content' : common_data,
        'place_info' : format_data
    }

    return result

def get_travel_detail(
    place_code: int
):

    if place_code is None or place_code < 1:
        return {
            'result' : 'fail',
            'msg' : '여행지 정보를 찾을 수 없습니다.'
        }

    try :
        with Session(engine) as session :
            sql_travel = text('''
                select *
                from travel_places
                where place_code = :place_code
                and place_private = 0
            ''')

            travel = session.execute(sql_travel, {
                'place_code' : place_code
            }).mappings().fetchone()

            if travel is None :
                return {
                    'result' : 'fail',
                    'msg' : '조회된 여행지 정보가 없거나 비공개 상태입니다.'
                }            

            travel = dict(travel)
            # 1. TourAPI 상세정보 수집 조건 확인
            # - place_content_id가 None이 아닌 경우
            # - place_detail_synced가 0인 경우
            if travel['place_content_id'] is not None and travel['place_detail_synced'] == 0 :

                print('[TourAPI] 상세정보 최초 수집 : ', travel['place_title'])

                # 2. API 호출에 필요한 변수 선언
                # - content_id
                # - content_type_id
                content_id = travel['place_content_id']
                content_type_id = travel['place_content_type_id']

                # 3. get_tour_common() 호출
                common_data = get_tour_common(content_id)

                # 4. get_tour_intro() 호출
                intro_data = get_tour_intro(content_id, content_type_id)

                # 5. format_tour_intro() 호출
                format_data = format_tour_intro(content_type_id, intro_data)

                # 6. save_tour_detail() 호출
                save_tour_detail(place_code, common_data, format_data)

                # 6-1. 기존 조회 트랜잭션 종료
                # - 새로 저장된 상세정보를 재조회하기 위함
                session.commit()

                # 7. 저장된 여행지 정보 재조회
                travel = session.execute(sql_travel, {
                    'place_code' : place_code
                }).mappings().fetchone()

                if travel is None :
                    return {
                        'result' : 'fail',
                        'msg' : '여행지 이용정보를 찾을 수 없습니다.'
                    }

                travel = dict(travel)
            # 8. place_info를 딕셔너리로 변환
            travel['place_info'] = parse_travel_info(travel['place_info'])

            # 9. 여행지 상세정보 반환
            return travel
        
    except SQLAlchemyError as e :
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='기존 여행지 정보를 조회하는 중 데이터베이스 오류가 발생했습니다. 잠시 후 다시 시도해주세요.'
        )

def add_travel_bookmark(
    user_code: int,
    place_code: int
):
    # 1. user_code 및 place_code 유효성 확인
    # - None 여부 확인
    # - 1 미만의 값인지 확인
    # - 유효하지 않은 경우 실패 딕셔너리 반환
    if user_code is None or place_code is None or user_code < 1 or place_code < 1:
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 코드입니다.'
        }

    # 2. try 블록 및 MariaDB Session 생성
    try :
        with Session(engine) as session :
            # 3. 여행지 존재 및 공개 여부 확인
            sql_travel = text('''
                select *
                from travel_places
                where place_code = :place_code
                and place_private = 0
            ''')

            travel = session.execute(sql_travel,{
                'place_code' : place_code
            }).mappings().fetchone()

            if travel is None :
                return {
                    'result' : 'fail',
                    'msg' : '존재하지 않거나 비공개인 여행지입니다.'
                }

            # 4. 기존 북마크 중복 여부 확인
            sql_bookmark = text('''
                select *
                from travel_bookmarks
                where user_code = :user_code
                and place_code = :place_code
            ''')

            bookmark = session.execute(sql_bookmark, {
                'user_code' : user_code,
                'place_code' : place_code
            }).mappings().fetchone()

            if bookmark is not None :
                return {
                    'result' : 'fail',
                    'msg' : '이미 존재하는 북마크입니다.'
                }

            # 5. 북마크 INSERT
            sql_bookmark_insert = text('''
                insert into travel_bookmarks
                (user_code, place_code)
                values
                (:user_code, :place_code)
            ''')

            session.execute(sql_bookmark_insert,{
                'user_code' : user_code,
                'place_code' : place_code
            })

            # 6. session.commit() 실행
            session.commit()

            # 7. 북마크 등록 성공 결과 반환
            return {
                'result' : 'success',
                'msg' : '북마크 등록이 완료되었습니다.'
            }
            
    # 8. SQLAlchemyError 예외 처리
    except SQLAlchemyError as e:
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='여행지 북마크 등록 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

def delete_travel_bookmark(
    user_code: int,
    place_code: int
):
    # 1. user_code 및 place_code 유효성 확인
    # - None 여부 확인
    # - 1 미만의 값인지 확인
    # - 유효하지 않은 경우 실패 딕셔너리 반환
    if user_code is None or place_code is None or user_code < 1 or place_code < 1:
        return {
            'result' : 'fail',
            'msg' : '유효하지 않은 코드입니다.'
        }

    # 2. try 블록 및 MariaDB Session 생성
    try: 
        with Session(engine) as session :
            # 3. 기존 북마크 존재 여부 확인
            # - user_code와 place_code를 조건으로 조회
            # - 조회 결과가 None인 경우 실패 딕셔너리 반환
            sql_bookmark = text('''
                select *
                from travel_bookmarks
                where user_code = :user_code
                and place_code = :place_code
            ''')

            bookmark = session.execute(sql_bookmark,{
                'user_code' : user_code,
                'place_code' : place_code
            }).mappings().fetchone()

            if bookmark is None :
                return {
                    'result' : 'fail',
                    'msg' : '존재하지 않는 북마크입니다.'
                }

            # 4. 북마크 DELETE
            # - user_code와 place_code를 모두 조건으로 사용
            sql_delete = text('''
                delete from travel_bookmarks
                where user_code = :user_code
                and place_code = :place_code
            ''')

            session.execute(sql_delete, {
                'user_code' : user_code,
                'place_code' : place_code
            })

            # 5. session.commit() 실행
            session.commit()

            # 6. 북마크 삭제 성공 결과 반환
            return {
                'result' : 'success',
                'msg' : '북마크가 정상적으로 삭제되었습니다.'
            }

    # 7. SQLAlchemyError 예외 처리
    except SQLAlchemyError as e:
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='여행지 북마크 삭제 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

def get_travel_bookmark_status(
    user_code: int,
    place_code: int
):
    # 1. user_code 및 place_code 유효성 확인
    # - None 여부 확인
    # - 1 미만의 값인지 확인
    # - 유효하지 않은 경우 False 반환
    if user_code is None or place_code is None or user_code < 1 or place_code < 1:
        return False

    # 2. try 블록 및 MariaDB Session 생성
    try :
        with Session(engine) as session :
            # 3. 기존 북마크 존재 여부 확인
            # - travel_bookmarks 테이블 조회
            # - user_code와 place_code를 조건으로 사용
            # - 조회 결과를 bookmark 변수에 저장
            sql_bookmark = text('''
                select *
                from travel_bookmarks
                where user_code = :user_code
                and place_code = :place_code
            ''')

            bookmark = session.execute(sql_bookmark, {
                'user_code' : user_code,
                'place_code' : place_code
            }).mappings().fetchone()

            # 4. 북마크 등록 여부 반환
            # - bookmark가 존재하면 True
            # - bookmark가 존재하지 않으면 False
            if bookmark is not None :
                return True
            else :
                return False

    # 5. SQLAlchemyError 예외 처리
    except SQLAlchemyError as e:
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='여행지 북마크 상태 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

def get_travel_bookmark_codes(
    user_code: int
):
    # 1. user_code 유효성 확인
    # - None 여부 확인
    # - 1 미만의 값인지 확인
    # - 유효하지 않은 경우 빈 리스트 반환
    if user_code is None or user_code < 1:
        return []
    
    # 2. try 블록 및 MariaDB Session 생성
    try :
        with Session(engine) as session :
            # 3. 회원별 북마크 여행지코드 조회
            # - travel_bookmarks 테이블 조회
            # - place_code 컬럼만 조회
            # - user_code를 조건으로 사용
            # - 조회 결과를 bookmarks 변수에 저장
            sql_bookmarks = text('''
                select place_code
                from travel_bookmarks
                where user_code = :user_code
            ''')

            bookmarks = session.execute(sql_bookmarks, {
                'user_code' : user_code
            }).mappings().fetchall()

            # 4. 여행지코드 리스트 생성
            # - 빈 리스트 생성
            # - for문을 통해 조회 결과 반복
            # - 각 place_code를 리스트에 추가
            bookmark_codes = []

            for code in bookmarks :
                bookmark_codes.append(code.get('place_code'))

            # 5. 여행지코드 리스트 반환
            return bookmark_codes

    # 6. SQLAlchemyError 예외 처리
    except SQLAlchemyError as e:
        print('[MariaDB] 오류가 발생했습니다 : ', type(e).__name__)
        raise HTTPException(
            status_code=503,
            detail='여행지 북마크 코드 조회 중 데이터베이스 오류가 발생했습니다. 다시 시도해주세요.'
        )

# 지역별 시군구 목록 조회 API

# 1. GET Router 등록
# - /travel/api/districts
@router.get('/travel/api/districts')
# 2. 함수 선언
# - travel_api_districts
# - region: str
def travel_api_districts(region: str) :

    # 3. 시군구 목록 조회
    # - get_travel_districts() 호출
    # - region 전달
    # - 반환값을 districts에 저장
    districts = get_travel_districts(region)

    # 4. 조회 결과 반환
    # - 딕셔너리 형태
    # - result : success
    # - districts : 조회된 시군구 목록
    return {
        'result' : 'success',
        'districts' : districts
    }
    
@router.get('/travel/api/list')
def travel_api_list(
    keyword: str | None = Query(default=None, max_length=200),
    region: str | None = None,
    content_type: int | None = None,
    page: int = Query(default=1, ge=1),
    sort: str = 'default',
    district: str | None = None
):

    # 1. travel_api_list() 매개변수 추가
    # - district
    # - 자료형 : str | None
    # - 기본값 : None

    # 2. get_travel_list() 호출 부분 수정
    # - district 매개변수 전달
    # - 기존 sort 전달 방식 참고
    
    return get_travel_list(
        keyword,
        region,
        content_type,
        page,
        sort=sort,
        district=district
    )

if __name__ == '__main__' :
    # combine_datas()
    # add_datas()
    # print(es_index())
    # es_add_datas()
    print(es.ping())
    # travel_embedding_datas()
    # travel_test_embedding()
    # datas = travel_embedding_datas()

    # print('전체 데이터 수:', len(datas))

    # for data in datas:
    #     print('-------------------------')
    #     print('place_code:', data['place_code'])
    #     print(data['content'])
    # travel_embedding_with_openai()
    # datas = travel_embedding_with_openai()

    # print('전체 데이터 수:', len(datas))

    # for data in datas:
    #     print('-------------------------')
    #     print('place_code:', data['place_code'])
    #     print('벡터 차원:', len(data['embedding']))
    #     print('벡터 일부:', data['embedding'][:5])
    # actions = travel_embedding_update()

    # print('전체 데이터 수:', len(actions))
    # print('작업 유형:', actions[0]['_op_type'])
    # print('대상 인덱스:', actions[0]['_index'])
    # print('문서 ID:', actions[0]['_id'])
    # print('수정 대상 필드:', actions[0]['doc'].keys())
    # print('벡터 차원:', len(actions[0]['doc']['embedding']))

    # datas = travel_embedding_datas()

    # total_count = len(datas)

    # batch_size = 100
    # batch_count = 0

    # total_succ = 0
    # total_errors = []
    # for idx_start in range(0, len(datas), batch_size) :
    #     try :
    #         # data = datas[idx_start:idx_start+batch_size]
    #         data = [ item.copy() for item in datas[idx_start:idx_start+batch_size] ]
    #         batch_count += 1

    #         print('현재 배치 번호 : ', batch_count)
    #         print('현재 배치의 데이터 수 : ', len(data))

    #         print('현재 배치의 처음 place_code : ', data[0]['place_code'])
    #         print('현재 배치의 마지막 place_code : ', data[-1]['place_code'])

    #         embedding_datas = travel_embedding_with_openai(data)

    #         print('임베딩 생성 완료 데이터 수:', len(embedding_datas))
    #         print('첫 번째 벡터 차원:', len(embedding_datas[0]['embedding']))
    #         print('마지막 벡터 차원:', len(embedding_datas[-1]['embedding']))

    #         actions = travel_embedding_update(embedding_datas)

    #         succ, errors = helpers.bulk(
    #             es,
    #             actions,
    #             stats_only=False,
    #             raise_on_error=False,
    #             # refresh=True
    #         )

    #         total_succ += succ
    #         total_errors.extend(errors)

            
    #         total_processed = total_succ + len(total_errors)

    #         progress = (total_processed / total_count) * 100
    #         print(f'진행률 : {progress:.2f}%')

    #         print('현재 배치 성공 건수:', succ)
    #         print('현재 배치 실패 건수:', len(errors))

    #         print('누적 성공 건수:', total_succ)
    #         print('누적 실패 건수:', len(total_errors))

    #         if len(errors) > 0:
    #             print('오류 목록:', errors)
    #             break

    #     except Exception as e:
    #         print('오류 : ', e)
    #         print('오류 발생 한 배치 번호 : ', batch_count)
    #         break

    # es.indices.refresh(index=ES_INDEX)
    
    # print('전체 배치 횟수 : ', batch_count)

    # if total_count > 0:
    #     print(f'최종 성공률 : {(total_succ/total_count)*100:.2f}%')
    # else:
    #     print('처리할 데이터가 없습니다.')

    # print('전체 처리 대상:', total_count)
    # print('최종 성공 건수:', total_succ)
    # print('최종 실패 건수:', len(total_errors))
    # print('최종 오류 목록:', total_errors)

    # result = es.search(
    #     index=ES_INDEX,
    #     size=0,
    #     aggs={
    #         'private_count': {
    #             'terms': {
    #                 'field': 'place_private'
    #             }
    #         }
    #     }
    # )
    # result = es.get(
    #     index=ES_INDEX,
    #     id=45524
    # )

    # place_codes = [1, 97, 101, 45524]

    # for i in place_codes :
    #     result = es.exists(
    #         index=ES_INDEX,
    #         id=i
    #     )

    #     print(result)

    # db_codes = []
    # with Session(engine) as session :
    #     sql = text('''
    #         select place_code
    #         from travel_places
    #         where place_title not like '[가상]%'
    #         and place_title != '휴먼교육센터'
    #     ''')

    #     result = session.execute(sql).mappings().fetchall()
    #     print(len(result))
        
    #     for item in result :
    #         db_codes.append(item['place_code'])

    #     print('-' * 30)
    #     print(len(db_codes))
    #     print(db_codes[:10])
    #     print(type(db_codes[0]))

    # es_codes = []

    # result = helpers.scan(
    #     es,
    #     index=ES_INDEX,
    #     query={
    #         'query' : {
    #             'match_all' : {}
    #         },
    #         '_source' : False
    #     }
    # )

    # for item in result :
    #     es_codes.append(int(item['_id']))

    # print('-' * 30)
    # print(len(es_codes))
    # print(es_codes[:10])
    # print(type(es_codes[0]))

    # db_set = set(db_codes)
    # es_set = set(es_codes)

    # print('-' * 30)
    # print('db_set : ', len(db_set))
    # print('es_set : ', len(es_set))
    # print('PK일치여부 : ', db_set == es_set)

    # missing_codes = db_set - es_set
    # extra_codes = es_set - db_set
    # common_codes = db_set & es_set
    # all_codes = db_set | es_set

    # print('-' * 30)
    # print('ES 누락 데이터 개수  : ', len(missing_codes))
    # print('ES 초과 데이터 개수 : ', len(extra_codes))
    # print('공통 데이터 개수 : ', len(common_codes))
    # print('전체 고유 데이터 개수 : ', len(all_codes))
    # print('ES 누락 PK : ', set(missing_codes))
    # print('ES 초과 PK : ', set(extra_codes))

    # print('-' * 30)
    # result = helpers.scan(
    #     es,
    #     index=ES_INDEX,
    #     query={
    #         'query' : {
    #             'match_all' : {}
    #         },
    #         '_source' : ['place_code']
    #     }
    # )

    # mismatch_codes = []
    # checked_count = 0

    # for item in result :
    #     doc_id = item['_id']
    #     place_code = str(item['_source']['place_code'])

    #     checked_count += 1
    #     if doc_id != place_code :
    #         mismatch_codes.append({
    #             '_id' : doc_id,
    #             'place_code' : place_code
    #         })

    # print('ES 내부 식별자 검증 개수 : ', checked_count)
    # print('ES 내부 식별자 불일치 개수 : ', len(mismatch_codes))
    # print('ES 내부 식별자 불일치 목록 : ', mismatch_codes)

    pass

@router.get("/travel/list")
def travel_list(
    request: Request,
    keyword: str | None = Query(default=None, max_length=200),
    region: str | None = None,
    content_type: int | None = None,
    page: int = Query(default=1, ge=1),
    sort: str = 'default',
    district: str | None = None
):

    # 1. 기존 화면 Router 매개변수 추가
    # - district
    # - 자료형 : str | None
    # - 기본값 : None


    
    # 1. 오류 메시지 및 상태 코드 초기화
    error_message = None
    status_code = 200

    result = {
        'result' : [],
        'page' : page,
        'page_size' : 15,
        'total_count' : 0,
        'total_pages' : 0
    }

    try:
        # 2. 기존 get_travel_list() 호출 부분 수정
        # - district 매개변수 전달
        # - sort=sort 전달 방식 참고
        result = get_travel_list(
            keyword,
            region,
            content_type,
            page,
            sort=sort,
            district=district
        )
    except HTTPException as e :
        error_message = e.detail
        status_code = e.status_code

    page_group_size = 10

    start_page = ((page - 1) // page_group_size) * page_group_size + 1
    end_page = start_page + page_group_size - 1

    total_pages = result['total_pages']

    if end_page > total_pages :
        end_page = total_pages

    
    return templates.TemplateResponse(request, "pages/travel/list.html",{
        'travel_places' : result['result'],
        'page' : result['page'],
        'page_size' : result['page_size'],
        'total_count' : result['total_count'],
        'total_pages' : result['total_pages'],
        'keyword' : keyword,
        'region' : region,
        'content_type' : content_type,
        'sort' : sort,
        'start_page' : start_page,
        'end_page' : end_page,
        'error_message' : error_message,
        'district' : district
    }, status_code=status_code)

@router.get("/travel/detail")
def travel_detail(
    request: Request,
    place_code: int):

    # 1. 오류 메시지 및 상태 코드 초기화
    error_message = None
    status_code = 200
    travel_detail = None

    try :
        response = get_travel_detail(place_code)

        if response.get('result') == 'fail' :
            error_message = response.get('msg')
            status_code = 404
        else :
            travel_detail = response
        
    except HTTPException as e:
        error_message = e.detail
        status_code = e.status_code

    return templates.TemplateResponse(request, "pages/travel/detail.html", {
        'travel_detail' : travel_detail,
        'error_message' : error_message,
        'KAKAO_MAP_API_KEY' : KAKAO_MAP_API_KEY
    }, status_code=status_code)

@router.post('/travel/api/bookmark/add')
def travel_bookmark_add(
    request: Request,
    place_code: int
):
    # 1. 로그인 여부 확인
    # - request.session에서 isLogin 가져오기
    # - 로그인하지 않은 경우 HTTPException 401 발생
    isLogin = request.session.get('isLogin')

    if isLogin is not True :
        raise HTTPException(
            status_code=401,
            detail='로그인이 필요한 서비스입니다.'
        )

    # 2. 로그인 회원코드 가져오기
    # - request.session에서 user_code 가져오기
    user_code = request.session.get('user_code')

    # 3. 회원코드 존재 여부 확인
    # - user_code가 None인 경우 HTTPException 401 발생
    # - 안내 메시지 : 로그인이 필요한 서비스입니다.
    if user_code is None :
        raise HTTPException(
            status_code=401,
            detail='로그인이 필요한 서비스입니다.'
        )

    # 4. add_travel_bookmark() 함수 호출
    response = add_travel_bookmark(user_code, place_code)

    # 5. 북마크 등록 결과 반환
    return response

@router.delete('/travel/api/bookmark/delete')
def travel_bookmark_delete(
    request: Request,
    place_code: int
):
    # 1. 로그인 여부 확인
    # - request.session에서 isLogin 가져오기
    # - 로그인하지 않은 경우 HTTPException 401 발생
    isLogin = request.session.get('isLogin')

    if isLogin is not True :
        raise HTTPException(
            status_code=401,
            detail='로그인이 필요한 서비스입니다.'
        )

    # 2. 로그인 회원코드 가져오기
    user_code = request.session.get('user_code')

    # 3. 회원코드 존재 여부 확인
    # - user_code가 None인 경우 HTTPException 401 발생
    if user_code is None :
        raise HTTPException(
            status_code=401,
            detail='로그인이 필요한 서비스입니다.'
        )

    # 4. delete_travel_bookmark() 함수 호출
    response = delete_travel_bookmark(user_code, place_code)

    # 5. 북마크 삭제 결과 반환
    return response

@router.get('/travel/api/bookmark/status')
def travel_bookmark_status(
    request: Request,
    place_code: int
):
    # 1. 로그인 여부 확인
    # - 로그인하지 않은 경우 HTTPException 401 발생
    isLogin = request.session.get('isLogin')

    if isLogin is not True :
        raise HTTPException(
            status_code=401,
            detail='로그인이 필요한 서비스입니다.'
        )

    # 2. 로그인 회원코드 가져오기
    user_code = request.session.get('user_code')

    # 3. 회원코드 존재 여부 확인
    # - user_code가 None인 경우 HTTPException 401 발생
    if user_code is None :
        raise HTTPException(
            status_code=401,
            detail='로그인이 필요한 서비스입니다.'
        )

    # 4. get_travel_bookmark_status() 함수 호출
    # - 조회 결과를 is_bookmarked 변수에 저장
    is_bookmarked = get_travel_bookmark_status(user_code, place_code)

    # 5. 북마크 조회 결과 딕셔너리 반환
    # - result : success
    # - is_bookmarked : 조회 결과
    return {
        'result' : 'success',
        'is_bookmarked' : is_bookmarked
    }

@router.get('/travel/api/bookmark/codes')
def travel_bookmark_codes(
    request: Request
):
    # 1. 로그인 여부 확인
    # - 로그인하지 않은 경우 HTTPException 401 발생
    isLogin = request.session.get('isLogin')

    if isLogin is not True :
        raise HTTPException(
            status_code=401,
            detail='로그인이 필요한 서비스입니다.'
        )

    # 2. 로그인 회원코드 가져오기
    user_code = request.session.get('user_code')

    # 3. 회원코드 존재 여부 확인
    # - user_code가 None인 경우 HTTPException 401 발생
    if user_code is None :
        raise HTTPException(
            status_code=401,
            detail='로그인이 필요한 서비스입니다.'
        )

    # 4. get_travel_bookmark_codes() 함수 호출
    # - 조회 결과를 bookmark_codes 변수에 저장
    bookmark_codes = get_travel_bookmark_codes(user_code)

    # 5. 북마크 코드 목록 조회 결과 딕셔너리 반환
    # - result : success
    # - bookmark_codes : 조회 결과
    return {
        'result' : 'success',
        'bookmark_codes' : bookmark_codes
    }