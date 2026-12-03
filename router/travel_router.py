"""travel 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request, Depends, Query, HTTPException
from fastapi.templating import Jinja2Templates

from typing import Any, Literal

from config import DATABASE_URL, ELASTIC_ENDPOINT, ES_INDEX, OPENAI_API_KEY

import traceback

from sqlalchemy import URL, text
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import create_engine, Session

from openai import OpenAI, OpenAIError

import json

# import util
# import pandas as pd

import os

from elasticsearch import Elasticsearch, ApiError, TransportError
es = Elasticsearch(ELASTIC_ENDPOINT)
from elasticsearch import helpers

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter(tags=['여행지 테스트'])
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

@router.get('/travel/test/match')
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

@router.get('/travel/test/term')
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

@router.get('/travel/test/filter')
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

@router.get('/travel/test/distance')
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

@router.get('/travel/test/nearby')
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

@router.get('/travel/test/combined')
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

@router.get('/travel/test/vector')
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

@router.get('/travel/test/embedding/missing')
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

@router.get('/travel/test/vector/region')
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

@router.get('/travel/test/vector/type')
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

@router.get('/travel/test/vector/combined')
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

@router.get('/travel/test/hybrid')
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

@router.get('/travel/test/hybrid/boost')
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

@router.get('/travel/test/hybrid/rrf')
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

    # return {
    #     'bm25' : response_bm25.body,
    #     'knn' : response_knn.body
    # }
    # return {
    #     'bm25_count': len(result_bm25),
    #     'knn_count': len(result_knn),
    #     'bm25': result_bm25,
    #     'knn': result_knn
    # }
    # return {
    #     'bm25_count': len(result_bm25),
    #     'knn_count': len(result_knn),
    #     'rrf_count': len(rrf_score),
    #     'rrf': rrf_score,
    #     'result' : result[:top_k]
    # }

    return {
        'bm25_count': len(result_bm25),
        'knn_count': len(result_knn),
        'rrf_count': len(rrf_score),
        'result': final_result
    }

# @router.get('/travel/test/hybrid/rrf/combined')
# def travel_test_hybrid_rrf_combined(
#     keyword: str = Query(..., min_length=1, max_length=200),
#     region: str | None = None,
#     content_type: int | None = None,
#     page: int = Query(default=1, ge=1),
#     # top_k: int = Query(default=5, ge=1, le=100),
#     candidate_size: int = Query(default=50, ge=1, le=200),
#     rank_constant: int = Query(default=60, ge=1, le=1000)
# ):

#     # def travel_hybrid_search(
#     #     keyword: str,
#     #     region: str | None = None,
#     #     content_type: int | None = None,
#     #     page: int = 1,
#     #     candidate_size: int = 50,
#     #     rank_constant: int = 60
#     # ):

#     result = travel_hybrid_search(
#         keyword,
#         region,
#         content_type,
#         page,
#         candidate_size,
#         rank_constant
#     )

#     # page_size = 15

#     # content_types = {
#     #     12:'관광지', 
#     #     14:'문화시설', 
#     #     15:'축제공연행사', 
#     #     28:'레포츠', 
#     #     32:'숙박', 
#     #     38:'쇼핑', 
#     #     39:'음식점'
#     # }

#     # keyword = keyword.strip()

#     # if keyword == "":
#     #     raise HTTPException(
#     #         status_code=400,
#     #         detail="검색어를 입력해주세요."
#     #     )

#     # filters = [
#     #     {'term' : {'place_private' : 0}}
#     # ]

#     # if region is not None :
#     #     region = region.strip()

#     #     if region == "" or region == "전체" :
#     #         region = None
#     #     else :
#     #         filters.append({
#     #             'term' : {'place_region' : region}
#     #         })

#     # if content_type is None or content_type == 0 :
#     #     content_type = None
#     # elif content_type is not None and content_type in content_types :
#     #     filters.append({
#     #         'term' : {'place_content_type_id' : content_type}
#     #     })
#     # else :
#     #     raise HTTPException(
#     #         status_code=400,
#     #         detail="관광 유형을 정확히 입력해주세요."
#     #     )

#     # client = OpenAI(api_key=OPENAI_API_KEY)

#     # result = client.embeddings.create(
#     #     model='text-embedding-3-small',
#     #     input=keyword,
#     #     encoding_format='float', # 임베딩 결과를 실수 리스트 형태로 반환
#     #     dimensions=768
#     # )

#     # keyword_embedding = result.data[0].embedding

#     # response_bm25 = es.search(
#     #     index=ES_INDEX,
#     #     query={
#     #         'bool' : {
#     #             'must' : [
#     #                 {'match' : {'place_title' : {'query' : keyword}}}
#     #             ],
#     #             'filter' : filters
#     #         }
#     #     },
#     #     size=candidate_size
#     # )

#     # response_knn = es.search(
#     #     index=ES_INDEX,
#     #     knn={
#     #         'field': 'embedding',
#     #         'query_vector': keyword_embedding,
#     #         'k': candidate_size,
#     #         'num_candidates': max(candidate_size * 2, 100),
#     #         'filter' : filters        
#     #     },
#     #     size=candidate_size
#     # )

#     # result_bm25 = []
#     # result_knn = []

#     # place_datas = {}

#     # # for idx, place_codes in enumerate(response_bm25) :
#     # #     place_code = place_codes['hits']['hits'][idx]['_source']['place_code']
#     # for item in response_bm25['hits']['hits'] :
#     #     code = item['_source']['place_code']

#     #     place_datas[code] = item['_source']

#     #     result_bm25.append(code)

#     # for item in response_knn['hits']['hits'] :
#     #     code = item['_source']['place_code']

#     #     place_datas[code] = item['_source']

#     #     result_knn.append(code)

#     # rrf_score = {}

#     # for rank, place_code in enumerate(result_bm25, start=1):
#     #     if rrf_score.get(place_code) :
#     #         rrf_score[place_code] += 1 / (rank_constant + rank)
#     #     else :
#     #         rrf_score[place_code] = 1 / (rank_constant + rank)

#     # for rank, place_code in enumerate(result_knn, start=1):
#     #     if rrf_score.get(place_code) :
#     #         rrf_score[place_code] += 1 / (rank_constant + rank)
#     #     else :
#     #         rrf_score[place_code] = 1 / (rank_constant + rank)

#     # result = sorted(
#     #     rrf_score.items(),
#     #     key=lambda x: x[1],
#     #     reverse=True
#     # )

#     # # page = 2
#     # # page_size = 10
#     # total_count = len(rrf_score)

#     # # 전체 페이지 수 계산

#     # total_pages = total_count // page_size

#     # if (total_count % page_size) != 0 :
#     #     total_pages += 1

#     # # 슬라이싱 시작 위치 계산
#     # start_idx = page_size * (page - 1)

#     # # 슬라이싱 종료 위치 계산
#     # end_idx = start_idx + page_size

#     # final_result = []

#     # for rank, (place_code, score) in enumerate(result[start_idx:end_idx], start=start_idx + 1):
#     #     if place_code in place_datas :

#     #         data = place_datas[place_code].copy()

#     #         data['rank'] = rank
#     #         data['rrf_score'] = score

#     #         final_result.append(data)


#     # return {
#     #     'keyword': keyword,
#     #     'filters': filters,
#     #     'bm25_count': len(result_bm25),
#     #     'knn_count': len(result_knn),
#     #     'rrf_count': len(rrf_score),
#     #     'result': final_result,
#     #     'page' : page,
#     #     'page_size' : page_size,
#     #     'total_count' : total_count,
#     #     'total_pages' : total_pages
#     # }

#     return result

@router.get('/travel/test/hybrid/rrf/combined')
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
    rank_constant: int = 60
):
    # 1. page_size = 15
    page_size = 15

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

    # 5. OpenAI 임베딩 생성
    try:
        # raise OpenAIError("테스트용 오류")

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
        # raise TransportError("테스트용 오류")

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

    # 10. 페이지네이션 계산
    # page = 2
    # page_size = 10
    total_count = len(rrf_score)

    # 전체 페이지 수 계산

    total_pages = total_count // page_size

    if (total_count % page_size) != 0 :
        total_pages += 1

    # 슬라이싱 시작 위치 계산
    start_idx = page_size * (page - 1)

    # 슬라이싱 종료 위치 계산
    end_idx = start_idx + page_size

    # 11. final_result 생성
    final_result = []

    for rank, (place_code, score) in enumerate(result[start_idx:end_idx], start=start_idx + 1):
        if place_code in place_datas :

            data = place_datas[place_code].copy()

            data['rank'] = rank
            data['rrf_score'] = score

            final_result.append(data)


    # 12. return 딕셔너리
    return {
        'keyword': keyword,
        'filters': filters,
        'bm25_count': len(result_bm25),
        'knn_count': len(result_knn),
        'rrf_count': len(rrf_score),
        'result': final_result,
        'page' : page,
        'page_size' : page_size,
        'total_count' : total_count,
        'total_pages' : total_pages
    }

@router.get('/travel/api/list')
def travel_api_list(
    keyword: str | None = Query(default=None, max_length=200),
    region: str | None = None,
    content_type: int | None = None,
    page: int = Query(default=1, ge=1),
):

    page_size = 15
    
    if keyword is not None :
        keyword = keyword.strip()

        if keyword == "" :
            keyword = None
        else :
            result = travel_hybrid_search(
                keyword,
                region,
                content_type,
                page
            )

            return {
                'result' : result['result'],
                'page' : result['page'],
                'page_size' : result['page_size'],
                'total_count' : result['total_count'],
                'total_pages' : result['total_pages']
            }

    try:
        # raise SQLAlchemyError("테스트용 오류")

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

            sql_travel_places = text(f'''
                select * 
                from travel_places
                {where_sql}
                order by place_code asc
                limit :place_page_view, :page_size
            ''')

            sql_travel_pages = text(f'''
                select count(*) as travelPage 
                from travel_places
                {where_sql}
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

    # print('자료형:', type(datas))
    # print('전체 데이터 수:', len(datas))
    # print('첫 번째 데이터:', datas[0])
    # print('마지막 데이터:', datas[-1])
    # datas = travel_embedding_datas()[:300]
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
    # try:
    #     # travel_hybrid_search(keyword="가나다라마바사아자차카"*21)
    #     # travel_hybrid_search(keyword="협재해수욕장")
    #     travel_api_list(
    #         keyword=None,
    #         region=None,
    #         content_type=None,
    #         page=1
    #     )


    # except HTTPException as e:
    #     print(e.status_code)
    #     print(e.detail)

    # result = es.count(index=ES_INDEX)

    # print(result)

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
def travel_list(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/list.html")

@router.get("/travel/detail")
def travel_detail(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/detail.html")

@router.get("/travel/places/2")
def travel_place_02(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_02.html")
