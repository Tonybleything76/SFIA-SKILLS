import json
from pathlib import Path
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app import rdf_store

router = APIRouter()

ROLES_PATH = Path(__file__).parent.parent / "roles.json"
_roles: list[dict] | None = None

EXPERIENCE_LEVELS = {
    "entry": "Entry Level",
    "practitioner": "Practitioner",
    "senior": "Senior / Lead",
    "principal": "Principal / Director",
}


def load_roles() -> list[dict]:
    global _roles
    if _roles is None:
        with open(ROLES_PATH) as f:
            _roles = json.load(f)
    return _roles


@router.get("/roles")
async def list_roles():
    return [
        {"id": r["id"], "title": r["title"], "description": r["description"], "icon": r["icon"]}
        for r in load_roles()
    ]


@router.get("/roles/{role_id}")
async def get_role(
    role_id: str,
    experience: Optional[str] = Query(None, description="entry | practitioner | senior | principal"),
):
    roles = load_roles()
    role = next((r for r in roles if r["id"] == role_id), None)
    if not role:
        raise HTTPException(status_code=404, detail=f"Role '{role_id}' not found")

    all_skills = rdf_store.get_all_skills()
    skill_map = {s["code"]: s for s in all_skills}

    # Determine which level range to use
    if experience and experience in role["levels"]:
        level_range = role["levels"][experience]
    else:
        # Return all levels, grouped
        experience = None

    results = {}
    for exp_key, exp_label in EXPERIENCE_LEVELS.items():
        level_range = role["levels"][exp_key]
        matched = []
        for code in role["core_skills"]:
            skill = skill_map.get(code)
            if not skill:
                continue
            overlap = [l for l in skill["levels_available"] if l in level_range]
            if overlap:
                matched.append({**skill, "relevant_levels": overlap})
        results[exp_key] = {
            "label": exp_label,
            "level_range": level_range,
            "skills": matched,
        }

    return {
        "id": role["id"],
        "title": role["title"],
        "description": role["description"],
        "icon": role["icon"],
        "experience_groups": results,
    }
