"""项目统计路由，依赖成员检查和汇总服务，由 main 注册。"""

from fastapi import APIRouter
from app.dependencies import Db, Current
from app.permissions import require_member
from app.services.statistics import summarize

router = APIRouter(tags=["统计"])


@router.get("/projects/{project_id}/statistics")
def statistics(project_id: int, db: Db, user: Current):
    """仅向项目成员展示汇总数据。"""
    require_member(db, project_id, user.id)
    return summarize(db, project_id)
