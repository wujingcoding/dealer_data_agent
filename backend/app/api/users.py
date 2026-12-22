"""个人资料接口，依赖 Current 和用户输入结构，由 main 注册。"""

from fastapi import APIRouter
from app.dependencies import Current, Db
from app.schemas.user import Profile, UserOut

router = APIRouter(prefix="/users", tags=["个人资料"])


@router.get("/me", response_model=UserOut)
def me(user: Current):
    """返回登录用户，用于刷新页面后恢复身份。"""
    return user


@router.patch("/me", response_model=UserOut)
def update_me(data: Profile, db: Db, user: Current):
    """修改自己的昵称。"""
    user.nickname = data.nickname
    db.commit()
    return user
