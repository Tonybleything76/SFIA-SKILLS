from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from app import rdf_store
from app.routers import skills, categories, levels, roles


@asynccontextmanager
async def lifespan(app: FastAPI):
    rdf_store.get_graph()
    rdf_store.get_all_skills()
    yield


app = FastAPI(title="SFIA 9 Skills Browser", lifespan=lifespan)

app.include_router(skills.router, prefix="/api")
app.include_router(categories.router, prefix="/api")
app.include_router(levels.router, prefix="/api")
app.include_router(roles.router, prefix="/api")

static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/")
async def root():
    return FileResponse(str(static_dir / "index.html"))
