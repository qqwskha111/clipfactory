from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api.routes import router
from .config import settings
from .db import init_db


app = FastAPI(title="ClipFactory")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

settings.storage_dir.mkdir(parents=True, exist_ok=True)

app.mount(
    "/files",
    StaticFiles(directory=str(settings.storage_dir)),
    name="files",
)


@app.on_event("startup")
def startup():
    init_db()


app.mount(
    "/",
    StaticFiles(directory=str(settings.frontend_dir), html=True),
    name="frontend",
)