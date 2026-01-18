from fastapi import APIRouter, Depends, HTTPException, status
from Database.db_models import UserDBModel as User, Role
from sqlalchemy.orm import Session
from Database.db import get_db
from models import Project
from Auth.security import verify_access_token

router = APIRouter(prefix="/projects", tags=["projects"], dependencies=[Depends(verify_access_token)])

# Dummy data
projects = [
    Project(id=1, name="Project Alpha", description="First project", owner_id=1),
    Project(id=2, name="Project Beta", description="Second project", owner_id=2),
]

def require_admin_access(token:str = Depends(verify_access_token), db:Session = Depends(get_db)):
    user_id = token.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    print(user.role)
    if user.role.value != Role.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )

@router.get("/")
def get_projects():
    """Get all projects - requires authentication"""
    return projects

@router.get("/{project_id}")
def get_project(project_id: int):
    """Get a specific project by ID - requires authentication"""
    for project in projects:
        if project.id == project_id:
            return project
    return {"error": "Project not found"}

@router.post("/")
def create_project(project: Project):
    """Create a new project - requires authentication"""
    projects.append(project)
    return project

@router.put("/{project_id}")
def update_project(project_id: int, updated_project: Project):
    """Update a project - requires authentication"""
    for index, project in enumerate(projects):
        if project.id == project_id:
            projects[index] = updated_project
            return updated_project
    return {"error": "Project not found"}

@router.delete("/{project_id}", dependencies=[Depends(require_admin_access)])
def delete_project(project_id: int):
    """Delete a project - requires authentication"""
    for i, project in enumerate(projects):
        if project.id == project_id:
            del projects[i]
            return {"message": "Project deleted"}
    return {"error": "Project not found"}
