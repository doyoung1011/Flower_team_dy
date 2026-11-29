"""travel 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request, Depends
from fastapi.templating import Jinja2Templates

from typing import Any, Literal

from config import DATABASE_URL, ELASTIC_ENDPOINT, ES_INDEX

import traceback

from sqlalchemy import URL, text
from sqlmodel import create_engine, Session

import json

# import util
# import pandas as pd

import os

from elasticsearch import Elasticsearch
es = Elasticsearch(ELASTIC_ENDPOINT)
from elasticsearch import helpers

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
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

if __name__ == '__main__' :
    # combine_datas()
    # add_datas()
    print(es_index())
    # es_add_datas()
    print(es.ping())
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

@router.get("/travel/places/3")
def travel_place_03(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_03.html")

@router.get("/travel/places/4")
def travel_place_04(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_04.html")

@router.get("/travel/places/5")
def travel_place_05(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_05.html")

@router.get("/travel/places/6")
def travel_place_06(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_06.html")

@router.get("/travel/places/7")
def travel_place_07(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_07.html")

@router.get("/travel/places/8")
def travel_place_08(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_08.html")

@router.get("/travel/places/9")
def travel_place_09(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_09.html")

@router.get("/travel/places/10")
def travel_place_10(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_10.html")

@router.get("/travel/places/11")
def travel_place_11(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_11.html")

@router.get("/travel/places/12")
def travel_place_12(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_12.html")

@router.get("/travel/places/13")
def travel_place_13(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_13.html")

@router.get("/travel/places/14")
def travel_place_14(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_14.html")

@router.get("/travel/places/15")
def travel_place_15(request: Request):
    return templates.TemplateResponse(request=request, name="pages/travel/place_15.html")
