from fastapi import FastAPI

from app.api.agents import router as agents_router
from app.api.auth import router as auth_router
from app.api.deployments import router as deployments_router
from app.api.executions import router as executions_router
from app.api.health import router as health_router

app = FastAPI(title="Visual Agent Builder API")
app.include_router(health_router, prefix="/api")
app.include_router(agents_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(deployments_router, prefix="/api")
app.include_router(executions_router, prefix="/api")
