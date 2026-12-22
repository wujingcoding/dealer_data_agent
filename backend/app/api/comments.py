"""评论接口，依赖任务可见性检查和用户表，由 main 注册。"""

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from app.dependencies import Db, Current
from app.models import User, Comment
from app.permissions import visible_task
from app.schemas.comment import CommentForm

router = APIRouter(tags=["评论"])


@router.get("/tasks/{task_id}/comments")
def comments(task_id: int, db: Db, user: Current):
    """联表查询作者，避免每条评论单独查询用户。"""
    visible_task(db, task_id, user.id)
    query = select(Comment, User.nickname).join(User).where(Comment.task_id == task_id)
    return [{"comment": row, "nickname": name} for row, name in db.execute(query.order_by(Comment.id))]


@router.post("/tasks/{task_id}/comments", status_code=201)
def create(task_id: int, data: CommentForm, db: Db, user: Current):
    """评论作者从登录会话获取。"""
    visible_task(db, task_id, user.id)
    comment = Comment(task_id=task_id, user_id=user.id, content=data.content)
    db.add(comment)
    db.commit()
    return comment


@router.delete("/comments/{comment_id}", status_code=204)
def remove(comment_id: int, db: Db, user: Current):
    """只有仍在项目内的作者可以删除自己的评论。"""
    comment = db.get(Comment, comment_id)
    if not comment:
        raise HTTPException(404, "评论不存在")
    visible_task(db, comment.task_id, user.id)
    if comment.user_id != user.id:
        raise HTTPException(403, "只能删除自己的评论")
    db.delete(comment)
    db.commit()
