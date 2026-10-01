from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware
from fastapi.middleware.cors import CORSMiddleware
from app.excel import router as excel_router
from app.printing import router as printing_router
from app.agent import router as agent_router

from app.auth import router as auth_router
from app.config import settings

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret,
    session_cookie="pesaje_session",
    same_site="lax",
    https_only=False,
)

app.include_router(auth_router)
app.include_router(excel_router)
app.include_router(printing_router)
app.include_router(agent_router)
@app.get("/health")
def health():
    return {"status": "ok"}