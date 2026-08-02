from fastapi import FastAPI

from app.api.routes import router

app = FastAPI(title="Research Agent API")

app.include_router(router)
