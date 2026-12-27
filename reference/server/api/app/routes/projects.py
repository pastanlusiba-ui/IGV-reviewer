from fastapi import APIRouter, Depends, HTTPException

from ..repository import WorkspaceConflictError, repository
from .auth import current_user
from ..schemas import (
    ProjectCreate,
    ProjectDetail,
    ProjectSummary,
    ProjectUpdate,
    ProjectWorkspaceSnapshot,
    WorkspaceConflictRecord,
    WorkspaceConflictResponse,
)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectSummary])
async def list_projects(user=Depends(current_user)) -> list[ProjectSummary]:
    return repository.list_projects(user)


@router.get("/{project_id}", response_model=ProjectDetail)
async def get_project(project_id: str, user=Depends(current_user)) -> ProjectDetail:
    project = repository.get_project(project_id, user)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.post("", response_model=ProjectDetail, status_code=201)
async def create_project(payload: ProjectCreate, user=Depends(current_user)) -> ProjectDetail:
    return repository.create_project(payload, user)


@router.put("/{project_id}", response_model=ProjectDetail)
async def update_project(project_id: str, payload: ProjectUpdate, user=Depends(current_user)) -> ProjectDetail:
    project = repository.update_project(project_id, payload, user)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("/{project_id}/workspace", response_model=ProjectWorkspaceSnapshot)
async def get_project_workspace(project_id: str, user=Depends(current_user)) -> ProjectWorkspaceSnapshot:
    workspace = repository.get_workspace(project_id, user)
    if not workspace:
        raise HTTPException(status_code=404, detail="Project workspace not found")
    return workspace


@router.get("/{project_id}/workspace/conflicts", response_model=list[WorkspaceConflictRecord])
async def list_project_workspace_conflicts(project_id: str, user=Depends(current_user)) -> list[WorkspaceConflictRecord]:
    project = repository.get_project(project_id, user)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return repository.list_workspace_conflicts(project_id, user)


@router.put("/{project_id}/workspace", response_model=ProjectWorkspaceSnapshot)
async def save_project_workspace(project_id: str, payload: ProjectWorkspaceSnapshot, user=Depends(current_user)) -> ProjectWorkspaceSnapshot:
    if payload.project_id != project_id:
        raise HTTPException(status_code=400, detail="Project ID mismatch")

    try:
        workspace = repository.save_workspace(project_id, payload, user)
    except WorkspaceConflictError as error:
        response = WorkspaceConflictResponse(
            message="A newer shared workspace version already exists. Reload the latest server copy before saving again.",
            latest_snapshot=error.latest_snapshot,
            conflict=error.conflict,
        )
        raise HTTPException(status_code=409, detail=response.model_dump(mode="json")) from error
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found")
    return workspace
