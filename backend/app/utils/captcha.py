"""图形验证码：生成 + Redis 一次性存取（防登录/注册接口爆破）

安全设计（每条都是硬约束）：
- 一次性消费：verify 用 GETDEL，取到即删（无论对错）——同 id 重放/复用直接失败
- TTL 5 分钟：EXPIRE 兜底，过期即失效
- 大小写不敏感：用户友好惯例，比对前统一 upper()
- 易混淆字符剔除：字符表去掉 O/0/I/1/L，避免用户分不清输错
- fail-closed：Redis 不可达时校验直接异常 → 500 兜底，宁可登录不可用也不放行爆破
"""
import base64
import io
import secrets
import string

from captcha.image import ImageCaptcha

# 验证码参数（自包含安全特性，不做运维可调项）
CODE_LENGTH = 4
CAPTCHA_TTL_SECONDS = 300
_ALPHABET = "".join(
    c for c in string.ascii_uppercase + string.digits if c not in "O0I1L"
)

# ── IP 频控/锁定（防刷题 + 防爆破，固定窗口计数器：INCR + 首次 EXPIRE）──
CAPTCHA_ISSUE_LIMIT = 10      # 每 IP 每分钟发题上限（人类刷新几次足够，脚本刷不动）
CAPTCHA_FAIL_LIMIT = 5        # 失败计数窗口内校验失败上限
CAPTCHA_FAIL_WINDOW = 900     # 失败计数窗口：15min
CAPTCHA_LOCK_SECONDS = 900    # 触发后锁定：15min（到期自动解锁）

_state = {"client": None}


def _get_client():
    """懒创建 Redis 客户端（与 redis_cache 同款 RESP2 兼容配置）"""
    if _state["client"] is None:
        import redis.asyncio as aioredis

        from app.config import settings
        _state["client"] = aioredis.from_url(
            settings.REDIS_URL,
            socket_connect_timeout=1.0,
            socket_timeout=1.0,
            protocol=2,
        )
    return _state["client"]


def generate_captcha() -> tuple[str, str, str]:
    """生成一题：返回 (captcha_id, 标准答案 code, PNG base64 data URL)"""
    code = "".join(secrets.choice(_ALPHABET) for _ in range(CODE_LENGTH))
    buf = io.BytesIO()
    ImageCaptcha(width=132, height=44).write(code, buf, format="PNG")
    captcha_id = secrets.token_hex(16)
    data_url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    return captcha_id, code, data_url


async def save_captcha(captcha_id: str, code: str) -> None:
    """存标准答案，TTL 到期自动清除（SET+EX 自 2.6.12 支持，比弃用的 setex 更老兼容）"""
    await _get_client().set(
        f"captcha:{captcha_id}", code, ex=CAPTCHA_TTL_SECONDS
    )


# 原子 getdel：GETDEL 命令 Redis 6.2 才有，老服务端（如 Windows Redis 3.0）不认；
# Lua 脚本（EVAL 自 2.6 起支持）等价实现，并消除"先读后删"的竞态窗口
_GETDEL_LUA = (
    "local v = redis.call('GET', KEYS[1]) "
    "if v then redis.call('DEL', KEYS[1]) end "
    "return v"
)


async def verify_captcha(captcha_id: str, user_input: str) -> bool:
    """校验并一次性消费：原子 get+del，错码/重放/过期统一 False"""
    if not captcha_id or not user_input:
        return False
    code = await _get_client().eval(_GETDEL_LUA, 1, f"captcha:{captcha_id}")
    if code is None:
        return False
    return user_input.strip().upper() == code.decode().upper()


async def captcha_issue_allowed(ip: str) -> bool:
    """发题频控：每 IP 每分钟 CAPTCHA_ISSUE_LIMIT 次，超限 False（429）"""
    key = f"ratelimit:captcha_issue:{ip}"
    client = _get_client()
    n = await client.incr(key)
    if n == 1:
        await client.expire(key, 60)
    return n <= CAPTCHA_ISSUE_LIMIT


async def captcha_locked(ip: str) -> bool:
    """锁定期内 True（验证码校验与发题都拒绝，到期 Redis EXPIRE 自动解锁）"""
    return await _get_client().get(f"ratelimit:captcha_lock:{ip}") is not None


async def record_captcha_fail(ip: str) -> None:
    """校验失败记一笔：窗口内达 CAPTCHA_FAIL_LIMIT 即落锁并清空计数
    （锁定期内的失败不再累计，解锁后重新数 5 次——持续爆破持续锁）"""
    key = f"ratelimit:captcha_fail:{ip}"
    client = _get_client()
    n = await client.incr(key)
    if n == 1:
        await client.expire(key, CAPTCHA_FAIL_WINDOW)
    if n >= CAPTCHA_FAIL_LIMIT:
        await client.set(f"ratelimit:captcha_lock:{ip}", "1", ex=CAPTCHA_LOCK_SECONDS)
        await client.delete(key)


async def clear_captcha_fail(ip: str) -> None:
    """校验成功即清零失败计数（正常用户偶尔手滑不会累积）"""
    await _get_client().delete(f"ratelimit:captcha_fail:{ip}")
