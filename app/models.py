from pydantic import BaseModel
from typing import Optional


class LevelDetail(BaseModel):
    level: int
    guiding_phrase: str
    description: str


class SkillSummary(BaseModel):
    code: str
    label: str
    description: str
    subcategory: str
    subcategory_slug: str
    top_category: Optional[str] = None
    levels_available: list[int] = []


class SkillDetail(SkillSummary):
    notes: Optional[str] = None
    url: Optional[str] = None
    level_breakdowns: list[LevelDetail] = []


class SubCategory(BaseModel):
    slug: str
    label: str


class CategoryNode(BaseModel):
    slug: str
    label: str
    subcategories: list[SubCategory] = []


class LevelSummary(BaseModel):
    level: int
    guiding_phrase: str
    essence: str
