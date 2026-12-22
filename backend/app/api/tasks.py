"""任务资源路径、参数与返回值，依赖任务服务和访问检查，由 main 注册。"""

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select
from app.dependencies import Db, Current
from app.models import User, TaskLog
from app.permissions import require_member, visible_task
from app.schemas.task import Status, Priority, TaskCreate, TaskPatch, TaskOut
from app.services import tasks

router = APIRouter(tags=["任务"])


@router.get("/projects/{project_id}/tasks")
def list_tasks(project_id: int, db: Db, user: Current, q: str = "", status: Status | None = None,
               priority: Priority | None = None, assignee_id: int | None = Query(None, ge=1),
               page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=100)):
    """按项目分页查询，可叠加标题、状态、优先级和负责人筛选。"""
    require_member(db, project_id, user.id)
    return tasks.search(db, project_id, q, status, priority, assignee_id, page, size)


@router.post("/projects/{project_id}/tasks", response_model=TaskOut, status_code=201)
def create(project_id: int, data: TaskCreate, db: Db, user: Current):
    """接收表单并返回新任务。"""
    return tasks.create_task(db, project_id, data, user.id)


@router.get("/tasks/{task_id}", response_model=TaskOut)
def detail(task_id: int, db: Db, user: Current):
    """获取一条可见的任务。"""
    return visible_task(db, task_id, user.id)


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def edit(task_id: int, data: TaskPatch, db: Db, user: Current):
    """加载资源，再由服务判断用户是否有权编辑。"""
    task = visible_task(db, task_id, user.id)
    return tasks.edit_task(db, task, user.id, data)


@router.delete("/tasks/{task_id}", status_code=204)
def remove(task_id: int, db: Db, user: Current):
    """只有创建者和项目负责人可以删除，子表由外键级联清理。"""
    task = visible_task(db, task_id, user.id)
    role = require_member(db, task.project_id, user.id).role
    if role != "owner" and task.creator_id != user.id:
        raise HTTPException(403, "无权删除该任务")
    db.delete(task)
    db.commit()


@router.get("/tasks/{task_id}/logs")
def logs(task_id: int, db: Db, user: Current):
    """按最新在前的顺序返回操作记录和操作人。"""
    visible_task(db, task_id, user.id)
    query = select(TaskLog, User.nickname).join(User).where(TaskLog.task_id == task_id)
    return [{"log": log, "nickname": name} for log, name in db.execute(query.order_by(TaskLog.id.desc()))]
