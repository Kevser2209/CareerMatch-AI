"""Job-description requirements layered on the compatible overlap score.

Required and preferred labels are assigned only when the sentence containing
a catalog skill also contains an explicit marker. Other skills stay uncertain.
An undetected skill is not evidence that the candidate lacks it.
"""

from __future__ import annotations

import re
from collections.abc import Callable

from services.nlp_analyzer import lowercase_bilingual
from services.recommendation_engine import build_analysis, build_learning_plan, round_score
from services.resume_analyzer import explicit_certifications, explicit_degrees, explicit_experience
from services.semantic_analyzer import SemanticAssessment, semantic_similarity
from services.skill_analyzer import categorize_skills, extract_skills

SemanticFn = Callable[[str, str], SemanticAssessment]

_SENTENCE = re.compile(r"[^.!?\n]+")
REQUIRED_MARKERS = (
    r"zorunlu\w*",
    r"gerekli\w*",
    r"aranan nitelik\w*",
    r"must have",
    r"\brequired\b",
    r"olmazsa olmaz",
)
PREFERRED_MARKERS = (
    r"tercih\w*",
    r"nice to have",
    r"\bpreferred\b",
    r"artı olur",
    r"arti olur",
    r"avantaj\w*",
)
UNDETECTED_NOTE = (
    "Özgeçmişte tespit edilemeyen bir gereksinim, adayın o beceriye sahip "
    "olmadığı anlamına gelmez. Farklı yazılmış veya hiç yazılmamış olabilir."
)


def _has_marker(text: str, marker: str) -> bool:
    return re.search(rf"(?<!\w){marker}", text) is not None


def _kind(sentence: str) -> str:
    lowered = lowercase_bilingual(sentence)
    required = any(_has_marker(lowered, marker) for marker in REQUIRED_MARKERS)
    preferred = any(_has_marker(lowered, marker) for marker in PREFERRED_MARKERS)
    if required and preferred:
        return "uncertain"
    if required:
        return "required"
    if preferred:
        return "preferred"
    return "unspecified"


def classify_job_skills(job_text: str) -> dict[str, list[str]]:
    """Classify catalog skills using explicit requirement language only."""
    status: dict[str, str] = {}
    for sentence in _SENTENCE.findall(job_text):
        kind = _kind(sentence)
        for skill in extract_skills(sentence):
            current = status.get(skill)
            if current is None or current == "unspecified":
                status[skill] = kind
            elif current != kind and kind != "unspecified":
                status[skill] = "uncertain"
    groups = {"required": [], "preferred": [], "uncertain": []}
    for skill, kind in status.items():
        if kind == "required":
            groups["required"].append(skill)
        elif kind == "preferred":
            groups["preferred"].append(skill)
        else:
            groups["uncertain"].append(skill)
    return groups


def analyze_job_match(
    resume_text: str,
    job_text: str,
    company: str | None = None,
    position: str | None = None,
    semantic_fn: SemanticFn | None = None,
) -> dict[str, object]:
    """Return the compatible analysis plus requirement and semantic details.

    ``semantic_fn`` defaults to the local semantic model. Tests pass a stub so
    the overall-score formula can be checked without loading weights.
    """
    analysis = build_analysis(resume_text, job_text, company, position)
    semantic = (semantic_fn or semantic_similarity)(resume_text, job_text)
    groups = classify_job_skills(job_text)
    resume_skills = set(analysis.resume_skills)
    matched = [skill for skill in groups["required"] if skill in resume_skills]
    undetected = [skill for skill in groups["required"] if skill not in resume_skills]
    preferred_missing = [skill for skill in groups["preferred"] if skill not in resume_skills]
    topics = [
        (skill, "İlan cümlesi bu beceriyi zorunlu bir gereksinim olarak işaret ediyor.")
        for skill in undetected
    ]
    topics.extend(
        (skill, "İlan cümlesi bu beceriyi tercih olarak işaret ediyor.")
        for skill in preferred_missing
    )
    notes = [
        "Genel skor mevcut TF-IDF ve katalog örtüşmesi formülüyle hesaplandı. "
        "Anlamsal skor bu formüle katılmaz.",
        UNDETECTED_NOTE,
        "Öğrenme planı kural tabanlıdır. Dış kurs, sertifika veya bağlantı önermez.",
    ]
    if semantic.warning:
        notes.append(semantic.warning)
    return {
        "analysis": analysis,
        "semantic_similarity": None if semantic.score is None else round_score(semantic.score),
        "similarity_method": semantic.method,
        "semantic_warning": semantic.warning,
        "skill_categories": categorize_skills(analysis.job_skills),
        "required_skills": groups["required"],
        "preferred_skills": groups["preferred"],
        "experience_requirements": explicit_experience(job_text),
        "education_requirements": explicit_degrees(job_text),
        "certification_requirements": explicit_certifications(job_text),
        "matched_requirements": matched,
        "undetected_requirements": undetected,
        "uncertain_requirements": groups["uncertain"],
        "learning_plan": build_learning_plan(topics),
        "method_notes": notes,
    }
