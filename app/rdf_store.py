from pathlib import Path
from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import SKOS, RDFS, RDF, OWL

SFIA = Namespace("https://rdf.sfia-online.org/9/ontology/")
SKILLS_NS = Namespace("https://rdf.sfia-online.org/9/skills/")
CATEGORIES_NS = Namespace("https://rdf.sfia-online.org/9/categories/")
LEVELS_NS = Namespace("https://rdf.sfia-online.org/9/lor/")
SKILLLEVELS_NS = Namespace("https://rdf.sfia-online.org/9/skilllevels/")
ATTRIBUTES_NS = Namespace("https://rdf.sfia-online.org/9/attributes/")

TTL_PATH = Path(__file__).parent.parent / "SFIA_9_2025-02-27.ttl"

PREFIXES = """
PREFIX sfia: <https://rdf.sfia-online.org/9/ontology/>
PREFIX skills: <https://rdf.sfia-online.org/9/skills/>
PREFIX skilllevels: <https://rdf.sfia-online.org/9/skilllevels/>
PREFIX levels: <https://rdf.sfia-online.org/9/lor/>
PREFIX categories: <https://rdf.sfia-online.org/9/categories/>
PREFIX attributes: <https://rdf.sfia-online.org/9/attributes/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
"""

_graph: Graph | None = None
_skill_cache: list[dict] | None = None


def get_graph() -> Graph:
    global _graph
    if _graph is None:
        _graph = Graph()
        _graph.parse(TTL_PATH, format="turtle")
    return _graph


def get_all_skills() -> list[dict]:
    global _skill_cache
    if _skill_cache is not None:
        return _skill_cache

    g = get_graph()
    query = PREFIXES + """
    SELECT ?skill ?code ?label ?description ?subcategory ?subcategoryLabel ?category ?categoryLabel
    WHERE {
        ?skill a sfia:Skill ;
               skos:notation ?code ;
               rdfs:label ?label ;
               sfia:skillDescription ?description ;
               sfia:skillCategory ?subcategory .
        ?subcategory skos:prefLabel ?subcategoryLabel .
        OPTIONAL {
            ?subcategory skos:broader ?category .
            ?category skos:prefLabel ?categoryLabel .
        }
    }
    ORDER BY ?label
    """
    results = g.query(query)

    skills = []
    for row in results:
        code = str(row.code)
        # get available levels
        levels = get_skill_levels_available(code)
        subcategory_uri = str(row.subcategory)
        subcategory_slug = subcategory_uri.split("/")[-1]
        skills.append({
            "code": code,
            "label": str(row.label),
            "description": str(row.description),
            "subcategory": str(row.subcategoryLabel),
            "subcategory_slug": subcategory_slug,
            "top_category": str(row.categoryLabel) if row.categoryLabel else None,
            "levels_available": levels,
        })

    _skill_cache = skills
    return _skill_cache


def get_skill_levels_available(code: str) -> list[int]:
    g = get_graph()
    query = PREFIXES + """
    SELECT ?levelNum
    WHERE {
        ?skill skos:notation ?code ;
               a sfia:Skill ;
               sfia:definedAtLevel ?skillLevel .
        ?skillLevel sfia:level ?level .
        ?level skos:notation ?levelNum .
    }
    ORDER BY ?levelNum
    """
    results = g.query(query, initBindings={"code": _lit(code)})
    return [int(row.levelNum) for row in results]


def get_skill_detail(code: str) -> dict | None:
    g = get_graph()
    query = PREFIXES + """
    SELECT ?label ?description ?notes ?url ?subcategory ?subcategoryLabel ?categoryLabel
    WHERE {
        ?skill skos:notation ?code ;
               a sfia:Skill ;
               rdfs:label ?label ;
               sfia:skillDescription ?description ;
               sfia:skillCategory ?subcategory .
        OPTIONAL { ?skill sfia:skillNotes ?notes }
        OPTIONAL { ?skill sfia:url ?url }
        ?subcategory skos:prefLabel ?subcategoryLabel .
        OPTIONAL {
            ?subcategory skos:broader ?category .
            ?category skos:prefLabel ?categoryLabel .
        }
    }
    """
    results = list(g.query(query, initBindings={"code": _lit(code)}))
    if not results:
        return None

    row = results[0]
    level_breakdowns = get_skill_level_breakdowns(code)
    subcategory_uri = str(row.subcategory)
    subcategory_slug = subcategory_uri.split("/")[-1]

    return {
        "code": code,
        "label": str(row.label),
        "description": str(row.description),
        "notes": str(row.notes) if row.notes else None,
        "url": str(row.url) if row.url else None,
        "subcategory": str(row.subcategoryLabel),
        "subcategory_slug": subcategory_slug,
        "top_category": str(row.categoryLabel) if row.categoryLabel else None,
        "levels_available": [lb["level"] for lb in level_breakdowns],
        "level_breakdowns": level_breakdowns,
    }


def get_skill_level_breakdowns(code: str) -> list[dict]:
    g = get_graph()
    query = PREFIXES + """
    SELECT ?levelNum ?levelDescription ?levelGuide
    WHERE {
        ?skill skos:notation ?code ;
               a sfia:Skill ;
               sfia:definedAtLevel ?skillLevel .
        ?skillLevel sfia:level ?level ;
                    sfia:skillLevelDescription ?levelDescription .
        ?level skos:notation ?levelNum ;
               sfia:levelGuidingPhrase ?levelGuide .
    }
    ORDER BY ?levelNum
    """
    results = g.query(query, initBindings={"code": _lit(code)})
    return [
        {
            "level": int(row.levelNum),
            "guiding_phrase": str(row.levelGuide),
            "description": str(row.levelDescription),
        }
        for row in results
    ]


def get_categories() -> list[dict]:
    g = get_graph()
    query = PREFIXES + """
    SELECT ?topCat ?topLabel ?subCat ?subLabel
    WHERE {
        ?topCat a sfia:Category ;
                skos:prefLabel ?topLabel .
        FILTER NOT EXISTS { ?topCat skos:broader ?any }
        OPTIONAL {
            ?subCat skos:broader ?topCat ;
                    skos:prefLabel ?subLabel .
        }
    }
    ORDER BY ?topLabel ?subLabel
    """
    results = g.query(query)
    categories: dict[str, dict] = {}
    for row in results:
        top_slug = str(row.topCat).split("/")[-1]
        top_label = str(row.topLabel)
        if top_slug not in categories:
            categories[top_slug] = {"slug": top_slug, "label": top_label, "subcategories": []}
        if row.subCat:
            sub_slug = str(row.subCat).split("/")[-1]
            categories[top_slug]["subcategories"].append({
                "slug": sub_slug,
                "label": str(row.subLabel),
            })
    return list(categories.values())


def get_levels() -> list[dict]:
    g = get_graph()
    query = PREFIXES + """
    SELECT ?levelNum ?guidingPhrase ?essence
    WHERE {
        ?level a sfia:Level ;
               skos:notation ?levelNum ;
               sfia:levelGuidingPhrase ?guidingPhrase ;
               sfia:levelEssence ?essence .
    }
    ORDER BY ?levelNum
    """
    results = g.query(query)
    return [
        {
            "level": int(row.levelNum),
            "guiding_phrase": str(row.guidingPhrase),
            "essence": str(row.essence),
        }
        for row in results
    ]


def _lit(value: str):
    from rdflib import Literal
    return Literal(value)
