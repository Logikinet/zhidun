from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.schemas.auth import LoginRequest, RegisterRequest, TokenOut, UserOut
from app.services.auth_service import (
    authenticate_user,
    create_access_token,
    get_current_user,
    register_user,
)

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post(
    "/register",
    response_model=UserOut,
    summary="用户注册",
    description="创建新用户账号。用户名和邮箱必须唯一。",
)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    user = register_user(db, data)
    return user


@router.post(
    "/login",
    response_model=TokenOut,
    summary="用户登录",
    description="使用用户名或邮箱登录，成功后返回 JWT 访问令牌。",
)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate_user(db, data)
    token, expires_in = create_access_token(str(user.id))
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": expires_in,
        "user": user,
    }


@router.get(
    "/me",
    response_model=UserOut,
    summary="获取当前用户信息",
    description="读取当前登录用户的账号信息。",
)
def me(current_user=Depends(get_current_user)):
    return current_user
