from fastapi import APIRouter, Request
from pydantic import BaseModel
from datetime import timedelta
from tortoise.exceptions import IntegrityError

from app.models.user import User
from app.utils.security import verify_password, get_password_hash, create_access_token
from app.utils.captcha import (
    generate_captcha, save_captcha, verify_captcha,
    captcha_issue_allowed, captcha_locked, record_captcha_fail, clear_captcha_fail,
)
from app.config import settings
from app.exceptions import AppException, AuthError, ErrorCode

router = APIRouter()


class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str
    nickname: str = ""
    captcha_id: str
    captcha_code: str


class LoginRequest(BaseModel):
    username: str
    password: str
    captcha_id: str
    captcha_code: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    nickname: str = ""


class CaptchaResponse(BaseModel):
    captcha_id: str
    image: str  # PNG data URL，前端直接 <img :src>


def _client_ip(request: Request) -> str:
    """取调用方 IP：反代（nginx）场景优先 X-Forwarded-For 首跳，直连取 socket 对端"""
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.get("/captcha", response_model=CaptchaResponse)
async def get_captcha(request: Request):
    """发一题验证码：图 + id；答案存 Redis（TTL 5min），提交时一次性校验

    发题侧双闸：锁定期拒绝 + 每分钟频控——防脚本无限刷题烧 CPU/Redis
    """
    ip = _client_ip(request)
    if await captcha_locked(ip) or not await captcha_issue_allowed(ip):
        raise AppException(ErrorCode.SYS_RATE_LIMITED)
    captcha_id, code, image = generate_captcha()
    await save_captcha(captcha_id, code)
    return CaptchaResponse(captcha_id=captcha_id, image=image)


async def _require_captcha(ip: str, captcha_id: str, captcha_code: str) -> None:
    """验证码前置校验（一次性消费）：先于查库/算 bcrypt，锁定期直接拒绝

    失败记入 IP 失败计数（窗口内达 5 次锁 15min）；成功清零——正常用户
    偶尔手滑不会累积，持续错码/爆破才会触发锁定
    """
    if await captcha_locked(ip):
        raise AppException(ErrorCode.SYS_RATE_LIMITED)
    if not await verify_captcha(captcha_id, captcha_code):
        await record_captcha_fail(ip)
        raise AuthError(ErrorCode.AUTH_CAPTCHA_INVALID)
    await clear_captcha_fail(ip)


@router.post("/register", response_model=TokenResponse)
async def register(req: RegisterRequest, request: Request):
    await _require_captcha(_client_ip(request), req.captcha_id, req.captcha_code)
    if await User.filter(username=req.username).exists():
        raise AuthError(ErrorCode.AUTH_USERNAME_TAKEN)
    if await User.filter(email=req.email).exists():
        raise AuthError(ErrorCode.AUTH_EMAIL_TAKEN)

    nickname = req.nickname or req.username
    try:
        user = await User.create(
            username=req.username,
            email=req.email,
            hashed_password=get_password_hash(req.password),
            nickname=nickname,
        )
    except IntegrityError:
        # 并发竞态兜底：exists 检查与 create 之间另一请求可能已插入同名/同邮箱，
        # 唯一约束是最终防线，捕获后转成友好的 409 而非 500
        if await User.filter(username=req.username).exists():
            raise AuthError(ErrorCode.AUTH_USERNAME_TAKEN) from None
        raise AuthError(ErrorCode.AUTH_EMAIL_TAKEN) from None

    token = create_access_token({"sub": str(user.id)},
                                timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    return TokenResponse(access_token=token, username=user.username, nickname=user.nickname)


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, request: Request):
    await _require_captcha(_client_ip(request), req.captcha_id, req.captcha_code)
    user = await User.get_or_none(username=req.username)
    if not user or not verify_password(req.password, user.hashed_password):
        raise AuthError(ErrorCode.AUTH_BAD_CREDENTIALS)
    token = create_access_token({"sub": str(user.id)},
                                timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    return TokenResponse(access_token=token, username=user.username, nickname=user.nickname)
