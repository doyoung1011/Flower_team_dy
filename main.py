"""FLOWER UI 검토용 실행 환경. 실제 인증·권한·DB·AI 처리는 구현하지 않았습니다."""
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from router import main_router, auth_router, travel_router, board_router, planner_router
from router import mypage_router, support_router, admin_router, layout_router, error_router

from fastapi.responses import RedirectResponse

from starlette.middleware.sessions import SessionMiddleware
from config import TEAM_SECRET_KEY

BASE_DIR = Path(__file__).resolve().parent
app = FastAPI(title="FLOWER UI Preview", docs_url="/docs", redoc_url="/redoc", openapi_url="/openapi.json")
# app = FastAPI(title="FLOWER UI Preview", docs_url=None, redoc_url=None, openapi_url=None)
# app.add_middleware(
#     SessionMiddleware,
#     secret_key=TEAM_SECRET_KEY,
#     same_site="lax",
#     https_only=False
# )
app.mount("/css", StaticFiles(directory=BASE_DIR / "css"), name="css")
app.mount("/js", StaticFiles(directory=BASE_DIR / "js"), name="js")
app.mount("/assets", StaticFiles(directory=BASE_DIR / "assets"), name="assets")

@app.middleware('http')
async def login_check(request: Request, call_next):
    path = request.url.path

    if request.session.get('isLogin') is True:
        if (path == '/auth' or path.startswith('/auth/')) and path != '/auth/logout':
            return RedirectResponse(url='/', status_code=303)

    public_path = (
        path == '/'
        or path == '/auth'
        or path.startswith('/auth/')
        or path == '/css'
        or path.startswith('/css/')
        or path == '/js'
        or path.startswith('/js/')
        or path == '/assets'
        or path.startswith('/assets/')
        or path == '/favicon.ico'
        or path == '/preview/info'
        or path == '/preview/terms'
        # 스웨거용 경로
        or path == '/docs'
        or path == '/openapi.json'
        or path == '/redoc'
    )

    if public_path:
        return await call_next(request)

    if request.session.get('isLogin') is not True:
        return RedirectResponse(url='/auth/login', status_code=303)

    if path == '/admin' or path.startswith('/admin/'):
        if request.session.get('user_role') != 'ADMIN':
            return RedirectResponse('/error/forbidden', status_code=303)

    return await call_next(request)

app.add_middleware(
    SessionMiddleware,
    secret_key=TEAM_SECRET_KEY
)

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