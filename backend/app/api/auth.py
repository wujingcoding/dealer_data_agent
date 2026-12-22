"""注册、登录和注销，依赖认证服务和 Cookie，挂载在 main 的 /api/auth 下。"""

from fastapi import APIRouter, Request, Response
from sqlalchemy import delete
from app.config import settings
from app.dependencies import Db
from app.models import LoginSession
from app.schemas.user import Login, Register, UserOut
from app.security import COOKIE, digest, LIFETIME
from app.services import auth

router = APIRouter(prefix="/auth", tags=["登录"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: Register, db: Db):
    """创建账号，返回安全的用户信息。"""
    return auth.register(db, data)


@router.post("/login", response_model=UserOut)
def login(data: Login, db: Db, response: Response):
    """设置浏览器自动携带、脚本无法直接读取的 Cookie。"""
    user, token = auth.login(db, data)
    response.set_cookie(COOKIE, token, max_age=LIFETIME, httponly=True,
                        samesite="lax", secure=settings.cookie_secure, path="/api")
    return user


@router.post("/logout", status_code=204)
def logout(db: Db, request: Request, response: Response):
    """使当前设备的会话失效，其他设备保持登录。"""
    token = request.cookies.get(COOKIE, "")
    db.execute(delete(LoginSession).where(LoginSession.token_hash == digest(token)))
    db.commit()
    response.delete_cookie(COOKIE, path="/api")
