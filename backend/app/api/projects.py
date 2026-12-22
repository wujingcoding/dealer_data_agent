"""项目管理入口，依赖权限、项目服务和成员查询，由 main 注册。"""

from fastapi import APIRouter
from sqlalchemy import select
from app.dependencies import Current, Db
from app.models import Project, Member, User
from app.permissions import require_member, require_owner
from app.schemas.project import AddMember, ProjectForm
from app.services import projects

router = APIRouter(prefix="/projects", tags=["项目"])


@router.get("")
def list_projects(db: Db, user: Current):
    """只显示本人参与的项目，并附带各项目中的角色。"""
    statement = select(Project.id, Project.name, Project.description, Member.role).join(Member)
    return db.execute(statement.where(Member.user_id == user.id).order_by(Project.id.desc())).mappings().all()


@router.post("", status_code=201)
def create(data: ProjectForm, db: Db, user: Current):
    """创建项目并成为项目负责人。"""
    return projects.create_project(db, data, user.id)


@router.get("/{project_id}")
def detail(project_id: int, db: Db, user: Current):
    """返回项目基本信息和当前用户的角色。"""
    member = require_member(db, project_id, user.id)
    project = db.get(Project, project_id)
    return {"id": project.id, "name": project.name, "description": project.description, "role": member.role}


@router.patch("/{project_id}")
def edit(project_id: int, data: ProjectForm, db: Db, user: Current):
    """更新名称和简介。"""
    require_owner(db, project_id, user.id)
    project = db.get(Project, project_id)
    project.name = data.name
    project.description = data.description
    db.commit()
    return project


@router.get("/{project_id}/members")
def members(project_id: int, db: Db, user: Current):
    """关联用户表，只选取需要展示的字段。"""
    require_member(db, project_id, user.id)
    statement = select(User.id, User.username, User.nickname, Member.role).join(Member)
    return db.execute(statement.where(Member.project_id == project_id).order_by(User.id)).mappings().all()


@router.post("/{project_id}/members", status_code=204)
def add(project_id: int, data: AddMember, db: Db, user: Current):
    """邀请已注册用户。"""
    require_owner(db, project_id, user.id)
    projects.add_member(db, project_id, data.username)


@router.delete("/{project_id}/members/{user_id}", status_code=204)
def remove(project_id: int, user_id: int, db: Db, user: Current):
    """由负责人移除指定成员。"""
    require_owner(db, project_id, user.id)
    projects.remove_member(db, project_id, user_id)
