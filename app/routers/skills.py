from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app import rdf_store
from app.models import SkillSummary, SkillDetail

router = APIRouter()


@router.get("/skills", response_model=list[SkillSummary])
async def list_skills(
    q: Optional[str] = None,
    level: Optional[int] = Query(None, ge=1, le=7),
    category: Optional[str] = None,
):
    skills = rdf_store.get_all_skills()

    if q:
        q_lower = q.lower()
        skills = [
            s for s in skills
            if q_lower in s["label"].lower()
            or q_lower in s["description"].lower()
            or q_lower in (s["subcategory"] or "").lower()
            or q_lower in (s["top_category"] or "").lower()
        ]

    if level is not None:
        skills = [s for s in skills if level in s["levels_available"]]

    if category:
        skills = [s for s in skills if s["subcategory_slug"] == category]

    return skills


@router.get("/skills/{code}", response_model=SkillDetail)
async def get_skill(code: str):
    skill = rdf_store.get_skill_detail(code.upper())
    if not skill:
        raise HTTPException(status_code=404, detail=f"Skill '{code}' not found")
    return skill
