"""Compare one resume with a small batch of job descriptions.

The resume text is supplied by the caller and is not read again here.
Ranking uses the existing overall overlap score.
"""

from __future__ import annotations

from services.job_analyzer import analyze_job_match
from services.recommendation_engine import build_learning_plan


def compare_jobs(
    resume_text: str,
    jobs: list[dict[str, str | None]],
) -> dict[str, object]:
    """Rank 2 to 5 job matches. ``jobs`` items contain description, company, position."""
    if not 2 <= len(jobs) <= 5:
        raise ValueError("Karşılaştırma 2 ile 5 iş ilanı kabul eder.")
    matches = [
        analyze_job_match(
            resume_text,
            str(job["job_description"]),
            job.get("company"),
            job.get("position"),
        )
        for job in jobs
    ]
    ranked = sorted(
        matches,
        key=lambda item: (
            -float(item["analysis"].overall_score),
            str(item["analysis"].company or ""),
            str(item["analysis"].position or ""),
        ),
    )
    requested: dict[str, int] = {}
    undetected: dict[str, int] = {}
    for item in ranked:
        for skill in item["analysis"].job_skills:
            requested[skill] = requested.get(skill, 0) + 1
        for skill in item["undetected_requirements"]:
            undetected[skill] = undetected.get(skill, 0) + 1
    common = sorted(
        [skill for skill, count in requested.items() if count == len(ranked)],
        key=str.casefold,
    )
    frequent = [
        {"skill": skill, "count": count}
        for skill, count in sorted(undetected.items(), key=lambda pair: (-pair[1], pair[0].casefold()))
    ]
    scores = [float(item["analysis"].overall_score) for item in ranked]
    topics = [
        (
            row["skill"],
            f"Bu beceri {row['count']} ilanda zorunlu gereksinim olarak geçti ve özgeçmişte tespit edilmedi.",
        )
        for row in frequent
    ]
    return {
        "results": [
            {"rank": index, "match": item}
            for index, item in enumerate(ranked, start=1)
        ],
        "common_requested_skills": common,
        "frequent_undetected_skills": frequent,
        "metrics": {
            "job_count": len(ranked),
            "best_overall_score": scores[0] if scores else None,
            "lowest_overall_score": scores[-1] if scores else None,
            "score_spread": round(max(scores) - min(scores), 1) if scores else None,
        },
        "development_priorities": build_learning_plan(topics),
        "notes": [
            "Sıralama, mevcut genel örtüşme skoruna göredir. İşe alım olasılığı değildir.",
            "Sık tespit edilemeyen beceriler, adayda olmadıkları anlamına gelmez.",
            "Öncelikler kural tabanlıdır ve dış eğitim bağlantısı içermez.",
        ],
    }
