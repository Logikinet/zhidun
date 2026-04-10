from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64, title="用户名", description="长度 3-64，需唯一")
    email: EmailStr = Field(title="邮箱", description="用于登录和通知，需唯一")
    password: str = Field(min_length=6, max_length=128, title="密码", description="长度 6-128")


class LoginRequest(BaseModel):
    username_or_email: str = Field(min_length=3, max_length=255, title="用户名或邮箱")
    password: str = Field(min_length=6, max_length=128, title="密码")


class UserOut(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str = Field(title="访问令牌")
    token_type: str = Field(default="bearer", title="令牌类型")
    expires_in: int = Field(title="过期秒数")
    user: UserOut = Field(title="用户信息")
