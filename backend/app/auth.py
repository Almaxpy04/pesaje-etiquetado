import bcrypt

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.config import settings
from fastapi.middleware.cors import CORSMiddleware


router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str

def require_auth(request: Request):
    username = request.session.get("username")

    if not username:
        raise HTTPException(
            status_code=401,
            detail="No autenticado",
        )

    return username


@router.post("/login")
def login(data: LoginRequest, request: Request):
    username_valid = data.username == settings.app_username

    password_valid = bcrypt.checkpw(
        data.password.encode(),
        settings.app_password_hash.encode(),
    )

    if not username_valid or not password_valid:
        raise HTTPException(
            status_code=401,
            detail="Usuario o contraseña incorrectos",
        )

    request.session["username"] = settings.app_username

    return {"message": "Login correcto"}

@router.get("/me")
def get_current_user(request: Request):
    username = require_auth(request)

    return {"username": username}

@router.post("/logout")
def logout(request: Request):
    request.session.clear()

    return {"message": "Sesión cerrada"}