from fastapi import APIRouter

from app.api.routes import (
    auth,
    columns,
    epics,
    issues,
    projects,
    sprints,
    sse,
    users,
    webhooks,
    workspaces,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(workspaces.router, prefix="/workspaces", tags=["workspaces"])
api_router.include_router(projects.router, prefix="/projects", tags=["projects"])
api_router.include_router(columns.router, prefix="/columns", tags=["columns"])
api_router.include_router(issues.router, prefix="/issues", tags=["issues"])
api_router.include_router(sprints.router, prefix="/sprints", tags=["sprints"])
api_router.include_router(epics.router, prefix="/epics", tags=["epics"])
api_router.include_router(webhooks.router, prefix="/webhooks", tags=["webhooks"])
api_router.include_router(sse.router, prefix="/sse", tags=["sse"])
