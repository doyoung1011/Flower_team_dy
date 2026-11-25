"""FLOWER UI 검토용 실행 환경. 실제 인증·권한·DB·AI 처리는 구현하지 않았습니다."""
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from router import main_router, auth_router, travel_router, board_router, planner_router
from router import mypage_router, support_router, admin_router, layout_router, error_router

from starlette.middleware.sessions import SessionMiddleware
from config import TEAM_SECRET_KEY

BASE_DIR = Path(__file__).resolve().parent
# app = FastAPI(title="FLOWER UI Preview", docs_url="/docs", redoc_url="/redoc", openapi_url="/openapi.json")
app = FastAPI(title="FLOWER UI Preview", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    SessionMiddleware,
    secret_key=TEAM_SECRET_KEY,
    same_site="lax",
    https_only=False
)
app.mount("/css", StaticFiles(directory=BASE_DIR / "css"), name="css")
app.mount("/js", StaticFiles(directory=BASE_DIR / "js"), name="js")
app.mount("/assets", StaticFiles(directory=BASE_DIR / "assets"), name="assets")

app.include_router(main_router.router)
app.include_router(auth_router.router)
app.include_router(travel_router.router)
app.include_router(board_router.router)
app.include_router(planner_router.router)
app.include_router(mypage_router.router)
app.include_router(support_router.router)
app.include_router(admin_router.router)
app.include_router(layout_router.router)
app.include_router(error_router.router)

# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run(app, host="127.0.0.1", port=8000)

if __name__ == '__main__' :
    import uvicorn
    uvicorn.run('main:app', port=8000, reload=True, host="0.0.0.0")
