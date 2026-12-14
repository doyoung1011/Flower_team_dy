import os
from dotenv import load_dotenv
from sqlalchemy import URL

load_dotenv()

ELASTIC_ENDPOINT = os.getenv('ELASTIC_ENDPOINT')
ELASTIC_API_KEY = os.getenv('ELASTIC_API_KEY')

ES_INDEX = os.getenv('ES_INDEX')

MARIADB_HOST = os.getenv('MARIADB_HOST')
MARIADB_PORT = os.getenv('MARIADB_PORT')
MARIADB_USER = os.getenv('MARIADB_USER')
MARIADB_PASSWORD = os.getenv('MARIADB_PASSWORD')
MARIADB_DATABASE = os.getenv('MARIADB_DATABASE')

GMAIL_ID = os.getenv('GMAIL_ID')
GMAIL_PW = os.getenv('GMAIL_PW')

TEAM_SECRET_KEY = os.getenv('TEAM_SECRET_KEY')

OCTOMO_API_KEY = os.getenv('OCTOMO_API_KEY')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

APIHUB_AUTH_KEY = os.getenv('APIHUB_AUTH_KEY')
SERVICE_KEY = os.getenv('SERVICE_KEY')

DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=os.getenv('MARIADB_USER'),
    password=os.getenv('MARIADB_PASSWORD'),
    host=os.getenv('MARIADB_HOST'),
    port=os.getenv('MARIADB_PORT'),
    database=os.getenv('MARIADB_DATABASE'),
)

TOUR_API_KEY = os.getenv('TOUR_API_KEY')

KAKAO_MAP_API_KEY = os.getenv('KAKAO_MAP_API_KEY')

KAKAO_API_KEY=os.getenv('KAKAO_API_KEY')