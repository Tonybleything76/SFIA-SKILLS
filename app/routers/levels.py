from fastapi import APIRouter
from app import rdf_store
from app.models import LevelSummary

router = APIRouter()


@router.get("/levels", response_model=list[LevelSummary])
async def list_levels():
    return rdf_store.get_levels()
