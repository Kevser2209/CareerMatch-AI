"""Boundary-aware technical skill extraction.

Skills are matched against a local catalog. A detected name means the alias
appeared in the text. A missing name means it was not detected, not that the
person lacks the skill.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from services.nlp_analyzer import lowercase_bilingual

CATALOG_PATH = Path(__file__).resolve().parents[1] / "data" / "skills.json"

# Drop a shorter skill only when its span sits inside a known false friend.
_FALSE_CONTAINMENTS: dict[str, frozenset[str]] = {
    "C": frozenset({"C++", "C#", "Objective-C"}),
    "Java": frozenset({"JavaScript"}),
}

_LEFT = r"(?<![\w.+#&-])"
_RIGHT = r"(?![A-Za-z_\u00C0-\u024F.+#&-])"


class SkillCatalogError(Exception):
    """Raised when the bundled skill catalog cannot be used."""


@dataclass(frozen=True)
class Skill:
    """One canonical skill and the aliases that should detect it."""

    name: str
    category: str
    aliases: tuple[str, ...]


def normalize_skill_text(text: str) -> str:
    """Normalize text while keeping symbols needed by names such as C++ and .NET."""
    lowered = lowercase_bilingual(text)
    lowered = lowered.replace("_", " ").replace("-", " ")
    cleaned = re.sub(r"[^\w\s.+#&/]", " ", lowered, flags=re.UNICODE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    cleaned = re.sub(r"\bc\s*\+\+", "c++", cleaned)
    cleaned = re.sub(r"\bc\s*#", "c#", cleaned)
    cleaned = re.sub(r"\bnode\s*\.\s*js\b", "node.js", cleaned)
    cleaned = re.sub(r"\basp\s*\.\s*net\b", "asp.net", cleaned)
    cleaned = re.sub(r"\breact\s*\.\s*js\b", "react.js", cleaned)
    cleaned = re.sub(r"\bvue\s*\.\s*js\b", "vue.js", cleaned)
    cleaned = re.sub(r"\bnext\s*\.\s*js\b", "next.js", cleaned)
    cleaned = re.sub(r"\bnuxt\s*\.\s*js\b", "nuxt.js", cleaned)
    cleaned = re.sub(r"\bexpress\s*\.\s*js\b", "express.js", cleaned)
    cleaned = re.sub(r"\bnest\s*\.\s*js\b", "nest.js", cleaned)
    return cleaned


def _compile_alias(alias: str) -> re.Pattern[str]:
    return re.compile(_LEFT + re.escape(alias) + _RIGHT)


def _load_catalog(path: Path) -> tuple[tuple[Skill, ...], tuple[tuple[re.Pattern[str], str], ...]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SkillCatalogError(f"Skill catalog not found: {path.name}") from exc
    except json.JSONDecodeError as exc:
        raise SkillCatalogError("Skill catalog is not valid JSON") from exc

    entries = payload.get("skills") if isinstance(payload, dict) else None
    if not isinstance(entries, list) or not entries:
        raise SkillCatalogError("Skill catalog does not contain a skill list")

    skills: list[Skill] = []
    compiled: list[tuple[re.Pattern[str], str]] = []
    owners: dict[str, str] = {}
    seen_names: set[str] = set()

    for entry in entries:
        if not isinstance(entry, dict):
            raise SkillCatalogError("Skill catalog contains an invalid entry")
        name = entry.get("name")
        category = entry.get("category")
        aliases = entry.get("aliases")
        if not isinstance(name, str) or not name.strip():
            raise SkillCatalogError("Skill catalog contains a skill without a name")
        if name in seen_names:
            raise SkillCatalogError(f"Duplicate skill name: {name}")
        if not isinstance(category, str) or not category.strip():
            raise SkillCatalogError(f"Skill has no category: {name}")
        if not isinstance(aliases, list) or not aliases:
            raise SkillCatalogError(f"Skill has no aliases: {name}")

        seen_names.add(name)
        normalized_aliases: list[str] = []
        seen_local: set[str] = set()
        for alias in aliases:
            if not isinstance(alias, str):
                raise SkillCatalogError(f"Invalid alias for {name}")
            key = normalize_skill_text(alias)
            if not key or key in seen_local:
                continue
            current_owner = owners.get(key)
            if current_owner is not None and current_owner != name:
                raise SkillCatalogError(
                    f"Alias conflict for '{key}' between {current_owner} and {name}"
                )
            owners[key] = name
            seen_local.add(key)
            normalized_aliases.append(key)
            compiled.append((_compile_alias(key), name))

        if not normalized_aliases:
            raise SkillCatalogError(f"Skill has no usable aliases: {name}")
        skills.append(Skill(name=name, category=category, aliases=tuple(normalized_aliases)))

    if len(skills) < 500:
        raise SkillCatalogError("Skill catalog must contain at least 500 skills")
    return tuple(skills), tuple(compiled)


_SKILLS, _COMPILED = _load_catalog(CATALOG_PATH)
_BY_NAME = {skill.name: skill for skill in _SKILLS}


def catalog_skills() -> tuple[Skill, ...]:
    """Return the canonical skills shipped with the backend."""
    return _SKILLS


def skill_category(name: str) -> str | None:
    """Return the catalog category for a canonical skill name."""
    skill = _BY_NAME.get(name)
    return skill.category if skill else None


def categorize_skills(names: list[str]) -> list[dict[str, object]]:
    """Group canonical skill names by catalog category."""
    grouped: dict[str, list[str]] = {}
    for name in names:
        category = skill_category(name) or "Diğer"
        bucket = grouped.setdefault(category, [])
        if name not in bucket:
            bucket.append(name)
    return [
        {"category": category, "skills": items}
        for category, items in sorted(grouped.items(), key=lambda item: item[0].casefold())
    ]


def skill_frequencies(text: str) -> list[dict[str, object]]:
    """Count non-overlapping catalog matches for each detected skill.

    Counts are evidence of how often an alias appeared. They are not a measure
    of proficiency.
    """
    if not isinstance(text, str) or not text.strip():
        return []
    normalized = normalize_skill_text(text)
    if not normalized:
        return []
    counts: dict[str, int] = {}
    spans: dict[str, set[tuple[int, int]]] = {}
    for pattern, name in _COMPILED:
        seen = spans.setdefault(name, set())
        for match in pattern.finditer(normalized):
            key = (match.start(), match.end())
            if key in seen:
                continue
            seen.add(key)
            counts[name] = counts.get(name, 0) + 1
    rows = [
        {"skill": name, "category": skill_category(name) or "Diğer", "count": count}
        for name, count in counts.items()
    ]
    rows.sort(key=lambda row: (-int(row["count"]), str(row["skill"]).casefold()))
    return rows


def _select_skills(hits: list[tuple[int, int, str]]) -> list[str]:
    blocked: set[int] = set()
    for index, (start, end, name) in enumerate(hits):
        containers = _FALSE_CONTAINMENTS.get(name)
        if not containers:
            continue
        for other_start, other_end, other_name in hits:
            if other_name not in containers:
                continue
            inside = start >= other_start and end <= other_end
            if inside and (start, end) != (other_start, other_end):
                blocked.add(index)
                break

    selected = [hit for index, hit in enumerate(hits) if index not in blocked]
    selected.sort(key=lambda hit: (hit[0], hit[1], hit[2]))
    ordered: list[str] = []
    seen: set[str] = set()
    for _start, _end, name in selected:
        if name not in seen:
            seen.add(name)
            ordered.append(name)
    return ordered


def extract_skills(text: str) -> list[str]:
    """Extract canonical skills from text in order of first appearance.

    The same skill is returned once. Java is not inferred from JavaScript, and
    C is not inferred from C++ or C#.
    """
    if not isinstance(text, str) or not text.strip():
        return []

    normalized = normalize_skill_text(text)
    if not normalized:
        return []

    hits: list[tuple[int, int, str]] = []
    for pattern, name in _COMPILED:
        for match in pattern.finditer(normalized):
            hits.append((match.start(), match.end(), name))
    return _select_skills(hits)


def compare_skills(
    resume_skills: list[str],
    job_skills: list[str],
) -> tuple[list[str], list[str], list[str]]:
    """Return matched, missing, and additional skills.

    Matched and missing skills follow the job description order. Additional
    skills follow the resume order.
    """
    resume_set = set(resume_skills)
    job_set = set(job_skills)
    matched = [skill for skill in job_skills if skill in resume_set]
    missing = [skill for skill in job_skills if skill not in resume_set]
    additional = [skill for skill in resume_skills if skill not in job_set]
    return matched, missing, additional
