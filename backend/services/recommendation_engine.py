"""Deterministic Turkish recommendations and score composition.

Scores are heuristic indicators of overlap. They are not hiring probabilities
and they are not evidence of competence.
"""

from __future__ import annotations

import math
from decimal import Decimal, ROUND_HALF_UP

from schemas import AnalysisResponse
from services.nlp_analyzer import textual_similarity
from services.skill_analyzer import compare_skills, extract_skills

SKILL_WEIGHT = Decimal("0.7")
TEXT_WEIGHT = Decimal("0.3")

DISCLAIMER = (
    "Skorlar sezgisel göstergelerdir. İşe alım olasılığı, mülakat sonucu "
    "veya yetkinlik kanıtı olarak yorumlanamaz."
)
WEIGHTING = (
    "Genel skor, beceri kapsama oranının %70'i ile metin benzerliğinin %30'u "
    "toplanarak hesaplanır. Beceri kapsama oranı, eşleşen ilan becerilerinin "
    "tespit edilen ilan becerisi sayısına bölümünün 100 ile çarpımıdır."
)
NO_JOB_SKILLS = (
    "İlan metninde katalogdaki teknik becerilerden hiçbiri tespit edilemedi. "
    "Beceri kapsama oranı hesaplanamadığı için null döner. Genel skor yalnızca "
    "metin benzerliğine dayanır. Bu durum, ilanın beceri gerektirmediği "
    "anlamına gelmez."
)
METHOD_NOTE = (
    "Öneriler yalnızca özgeçmiş ve ilan metninde tespit edilen ifadelerden üretilir. "
    "Tespit edilemeyen bir beceri, adayda kesinlikle yoktur anlamına gelmez."
)


def round_score(value: float) -> float:
    """Round a score to one decimal place with half-up rounding."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("score must be numeric")
    if not math.isfinite(float(value)):
        return 0.0
    clamped = min(100.0, max(0.0, float(value)))
    quantized = Decimal(str(clamped)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return float(quantized)


def coverage_percent(matched_count: int, job_skill_count: int) -> float | None:
    """Return matched job skills / detected job skills × 100.

    ``None`` means the job text produced no catalog skills, so coverage is
    undefined rather than zero.
    """
    if job_skill_count <= 0:
        return None
    matched = min(max(matched_count, 0), job_skill_count)
    return (matched / job_skill_count) * 100.0


def rounded_overall(coverage: float | None, textual: float) -> float:
    """Combine coverage and textual similarity, then round half-up.

    When coverage is missing, the overall score is the textual similarity.
    """
    textual_value = Decimal(str(textual if math.isfinite(textual) else 0.0))
    if coverage is None:
        raw = textual_value
    else:
        coverage_value = Decimal(str(coverage if math.isfinite(coverage) else 0.0))
        raw = (SKILL_WEIGHT * coverage_value) + (TEXT_WEIGHT * textual_value)
    if raw < 0:
        raw = Decimal("0")
    if raw > 100:
        raw = Decimal("100")
    return float(raw.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def _preview(names: list[str], limit: int = 12) -> str:
    if len(names) <= limit:
        return ", ".join(names)
    hidden = len(names) - limit
    return f"{', '.join(names[:limit])} ve {hidden} beceri daha"


def generate_recommendations(
    *,
    resume_skills: list[str],
    job_skills: list[str],
    missing_skills: list[str],
    additional_skills: list[str],
    textual_similarity_score: float,
) -> list[str]:
    """Build stable Turkish recommendations from detected overlap only."""
    recommendations: list[str] = []

    if not job_skills:
        recommendations.append(
            "İlan metninde tanımlı teknik beceri bulunamadı. Skor bu nedenle "
            "beceri listesine değil, metin benzerliğine dayanır. İlan, katalogda "
            "karşılığı olmayan bir araç adı kullanıyor olabilir."
        )
    elif not resume_skills:
        recommendations.append(
            "Özgeçmiş metninde tanımlı teknik beceri bulunamadı. Kullandığınız "
            "araçları yaygın teknik adlarıyla ayrı bir bölümde yazmak eşleşmeyi "
            "daha okunur kılar. Bu sonuç, listelenmeyen bir beceriye sahip "
            "olmadığınız anlamına gelmez."
        )
    elif not missing_skills:
        recommendations.append(
            "İlanda tespit edilen teknik becerilerin tamamı özgeçmiş metninde de "
            "geçiyor. Bu örtüşme yetkinlik kanıtı değildir; aynı adların iki "
            "metinde de bulunduğunu gösterir."
        )
    else:
        recommendations.append(
            "İş ilanında geçip özgeçmişte tespit edilemeyen beceriler: "
            f"{_preview(missing_skills)}. Bu beceriler farklı bir yazımla geçmiş "
            "veya metne hiç yazılmamış olabilir. Özgeçmişte gerçekten yer "
            "alıyorlarsa ilandaki yazıma yakın biçimde eklemeyi değerlendirebilirsiniz."
        )

    if textual_similarity_score < 40:
        recommendations.append(
            "Metin benzerliği düşük. İlandaki görev ve araç adlarından "
            "deneyiminize uyanları, kendi çalışmanızı doğru anlatacak şekilde "
            "özgeçmişe eklemeyi değerlendirebilirsiniz."
        )
    elif textual_similarity_score < 70:
        recommendations.append(
            "Metin benzerliği orta düzeyde. İlanın sorumluluk cümlelerine "
            "yaklaşan somut iş çıktıları benzerliği artırabilir."
        )
    else:
        recommendations.append(
            "Metin benzerliği yüksek. Özgeçmiş ve ilan benzer sözcükler kullanıyor."
        )

    if additional_skills:
        recommendations.append(
            "Özgeçmişte olup ilanda tespit edilmeyen ek beceriler: "
            f"{_preview(additional_skills)}. Bunlar ilan gereksinimi sayılmaz."
        )

    recommendations.append(METHOD_NOTE)
    return recommendations


def build_learning_plan(topics: list[tuple[str, str]], limit: int = 5) -> list[dict[str, object]]:
    """Build a rule-based study sequence from detected gaps.

    Topics are ``(skill, reason)`` pairs already supported by an analysis.
    The function does not add courses, certificates, or links.
    """
    plan: list[dict[str, object]] = []
    seen: set[str] = set()
    for skill, reason in topics:
        if skill in seen or len(plan) >= limit:
            continue
        seen.add(skill)
        sequence = len(plan) + 1
        plan.append(
            {
                "sequence": sequence,
                "topic": skill,
                "reason": reason,
                "objectives": [
                    f"{skill} teriminin ilanlarda hangi görevle birlikte geçtiğini ayırt etmek.",
                    f"{skill} ile ilgili gerçekten yaptığınız bir işi tek paragrafta anlatabilmek.",
                ],
                "activities": [
                    "Ürünün veya aracın resmi kavram listesini okuyun.",
                    "Kişisel veri içermeyen küçük bir örnek üzerinde aynı adımları tekrarlayın.",
                    "Özgeçmişe yalnızca uyguladığınız kullanımı, ilandaki yazıma yakın biçimde eklemeyi değerlendirin.",
                ],
                "portfolio_project": (
                    f"{skill} kullanarak kişisel veri içermeyen örnek bir senaryoyu "
                    "uçtan uca gösteren küçük bir uygulama taslağı hazırlayın."
                ),
                "method": "rule-based",
            }
        )
    return plan


def build_analysis(
    resume_text: str,
    job_text: str,
    company: str | None = None,
    position: str | None = None,
) -> AnalysisResponse:
    """Compare two texts and return the public analysis contract.

    Resume text is used only as an input to scoring. It is not copied into
    the response.
    """
    textual_raw, nlp_warnings = textual_similarity(resume_text, job_text)
    resume_skills = extract_skills(resume_text)
    job_skills = extract_skills(job_text)
    matched, missing, additional = compare_skills(resume_skills, job_skills)
    coverage = coverage_percent(len(matched), len(job_skills))

    warnings = [DISCLAIMER]
    if coverage is None:
        warnings.append(NO_JOB_SKILLS)
    else:
        warnings.append(WEIGHTING)
    warnings.extend(nlp_warnings)

    recommendations = generate_recommendations(
        resume_skills=resume_skills,
        job_skills=job_skills,
        missing_skills=missing,
        additional_skills=additional,
        textual_similarity_score=textual_raw,
    )
    return AnalysisResponse(
        overall_score=rounded_overall(coverage, textual_raw),
        textual_similarity=round_score(textual_raw),
        skill_match_score=None if coverage is None else round_score(coverage),
        matched_skills=matched,
        missing_skills=missing,
        additional_skills=additional,
        resume_skills=resume_skills,
        job_skills=job_skills,
        recommendations=recommendations,
        warnings=warnings,
        company=company,
        position=position,
    )
