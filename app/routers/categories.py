from fastapi import APIRouter
from app import rdf_store
from app.models import CategoryNode

router = APIRouter()


@router.get("/categories", response_model=list[CategoryNode])
async def list_categories():
    return rdf_store.get_categories()
