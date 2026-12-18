import base64, secrets, io, asyncio, time
from urllib.parse import parse_qs
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request, Depends, Header
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, Field
from PIL import Image
from service import Service

HERE=Path(__file__).resolve().parent
def create_app(engine, username, password):
    if not username or len(password)<12: raise ValueError('設定至少 12 字元的網站密碼')
    service=Service(engine)
    security=HTTPBasic(auto_error=False)
    cookie_token=secrets.token_urlsafe(48)
    def valid(u,p):
        return secrets.compare_digest(u.encode(),username.encode()) & secrets.compare_digest(p.encode(),password.encode())
    def auth(req:Request,c:HTTPBasicCredentials=Depends(security)):
        if req.url.path=='/login':return
        if c and valid(c.username,c.password):return
        if secrets.compare_digest(req.cookies.get('meow_auth',''),cookie_token):return
        if req.url.path=='/' and 'text/html' in req.headers.get('accept',''):
            raise HTTPException(303,headers={'Location':'/login'})
        raise HTTPException(401,'Login required')
    @asynccontextmanager
    async def lifespan(app):
        async def sweep():
            while True:
                await asyncio.sleep(60)
                service.prune()
        task=asyncio.create_task(sweep())
        try: yield
        finally:
            task.cancel()
            with service.lock: service.sessions.clear()
    app=FastAPI(lifespan=lifespan,dependencies=[Depends(auth)],docs_url=None,redoc_url=None,openapi_url=None)
    @app.middleware('http')
    async def guard(req:Request,call_next):
        if req.method=='POST' and int(req.headers.get('content-length','0') or 0)>12_000_000:
            return JSONResponse({'detail':'檔案過大'},413)
        response=await call_next(req)
        response.headers['Cache-Control']='no-store'
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Referrer-Policy']='no-referrer'
        return response
    def session(x_session:str=Header(default='')):
        try:return service.get(x_session)
        except KeyError:raise HTTPException(401,'工作階段已失效，請重整頁面') from None
    def run(fn):
        try:return fn()
        except ValueError as exc:raise HTTPException(400,'請求無法完成，請檢查輸入或重設。') from None
        except Exception:raise HTTPException(503,'分析服務暫時無法完成，請稍後重試或重設。') from None
    class Start(BaseModel):
        image:str=Field(max_length=11_200_000)
        context:str=Field(default='',max_length=1000)
    class Text(BaseModel):
        text:str=Field(max_length=500)
    class Trans(BaseModel):
        strings:list[str]=Field(max_length=150)
    def login_page(error=False):
        note='<p role="alert">帳號或密碼不正確，請再試一次。</p>' if error else ''
        return HTMLResponse('<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MeowLanguage 登入</title><style>*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;background:#fbf6ed;color:#342e28;font:16px system-ui,sans-serif}.card{width:min(92vw,400px);background:#fffdf8;border:1px solid #e7ded0;border-radius:20px;padding:32px;box-shadow:0 10px 45px #5d442315}h1{margin:0 0 8px;font-size:28px}p{color:#776e61}label{display:block;margin:15px 0 5px;font-weight:600}input,button{font:inherit;width:100%;padding:12px;border-radius:10px}input{border:1px solid #d9d0c3}button{margin-top:20px;background:#a94d2b;border:0;color:white;font-weight:700;cursor:pointer}</style><main class="card"><h1>🐈 MeowLanguage</h1><p>喵哩龜兒子・臨時測試網站</p>'+note+'<form method="post" action="/login"><label for="username">帳號 / Username</label><input id="username" name="username" autocomplete="username" required value="meow"><label for="password">密碼 / Password</label><input id="password" name="password" type="password" autocomplete="current-password" required><button>登入 / Sign in</button></form></main></html>',status_code=401 if error else 200)
    @app.get('/login')
    def login_get():return login_page()
    @app.post('/login')
    async def login_post(req:Request):
        if req.headers.get('sec-fetch-site')=='cross-site':raise HTTPException(403)
        data=await req.body()
        if len(data)>4096:raise HTTPException(413)
        form=parse_qs(data.decode('utf-8',errors='replace'))
        if not valid(form.get('username',[''])[0],form.get('password',[''])[0]):
            await asyncio.sleep(1)
            return login_page(True)
        response=RedirectResponse('/',status_code=303)
        response.set_cookie('meow_auth',cookie_token,httponly=True,secure=True,samesite='strict',path='/')
        return response
    @app.get('/')
    def index():return FileResponse(HERE/'static/index.html')
    @app.get('/styles.css')
    def css():return FileResponse(HERE/'static/styles.css',media_type='text/css')
    @app.get('/app.js')
    def js():return FileResponse(HERE/'static/app.js',media_type='application/javascript')
    @app.post('/api/session')
    def new():return run(lambda:{'token':service.create()})
    @app.get('/api/state')
    def status(s=Depends(session)):return service.status(s)
    @app.post('/api/start')
    def start(body:Start,s=Depends(session)):
        try:
            raw=base64.b64decode(body.image,validate=True)
            if len(raw)>8_000_000:raise ValueError()
            with Image.open(io.BytesIO(raw)) as im:
                if im.format not in ('JPEG','PNG','WEBP') or im.width*im.height>25_000_000:raise ValueError()
                im.verify()
        except Exception:raise HTTPException(400,'請使用 8 MB 以下的 JPEG、PNG 或 WebP 圖片') from None
        return run(lambda:service.start(s,raw,body.context))
    @app.post('/api/reply')
    def reply(body:Text,s=Depends(session)):return run(lambda:service.reply(s,body.text))
    @app.post('/api/followup')
    def followup(body:Text,s=Depends(session)):
        if not body.text.strip():raise HTTPException(400,'請輸入問題')
        return run(lambda:service.followup(s,body.text.strip()))
    @app.post('/api/translate')
    def translate(body:Trans,s=Depends(session)):
        if sum(map(len,body.strings))>25000:raise HTTPException(400,'翻譯長度超出限制')
        return run(lambda:{'translations':service.translate(s,body.strings)})
    @app.post('/api/reset')
    def reset(x_session:str=Header(default='')):
        service.reset(x_session)
        return {'ok':True}
    return app
