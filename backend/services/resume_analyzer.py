"""Rule-based reading of a resume text layer.

A section or fact is reported only when an explicit heading or phrase is
present. Missing evidence stays null. The raw resume is not returned.
"""

from __future__ import annotations

import re

from services.nlp_analyzer import lowercase_bilingual
from services.skill_analyzer import categorize_skills, extract_skills, skill_frequencies

SECTION_RULES: dict[str, re.Pattern[str]] = {
    "education": re.compile(
        r"^(eğitim|egitim|eğitim bilgileri|education|academic background)\b",
        re.IGNORECASE,
    ),
    "experience": re.compile(
        r"^(deneyim|iş deneyimi|is deneyimi|tecrübe|experience|work experience|employment)\b",
        re.IGNORECASE,
    ),
    "skills": re.compile(
        r"^(yetenekler|teknik beceriler|beceriler|skills|technical skills)\b",
        re.IGNORECASE,
    ),
    "projects": re.compile(r"^(projeler|projects|kişisel projeler)\b", re.IGNORECASE),
    "certifications": re.compile(
        r"^(sertifikalar|sertifika|certifications|certificates|licenses)\b",
        re.IGNORECASE,
    ),
    "languages": re.compile(
        r"^(diller|yabancı dil|yabanci dil|languages|language skills)\b",
        re.IGNORECASE,
    ),
    "contact": re.compile(r"^(iletişim|iletisim|contact|contacts)\b", re.IGNORECASE),
}

DEGREE_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("doktora", re.compile(r"\b(doktora|phd|ph\.d)\b", re.IGNORECASE)),
    ("yüksek lisans", re.compile(r"\b(yüksek lisans|yuksek lisans|master|msc|mba)\b", re.IGNORECASE)),
    ("lisans", re.compile(r"\b(lisans|bachelor|bsc|bs degree)\b", re.IGNORECASE)),
    ("ön lisans", re.compile(r"\b(ön lisans|on lisans|associate degree)\b", re.IGNORECASE)),
)

EXPERIENCE_RULE = re.compile(
    r"\b(\d{1,2})\s*\+?\s*(yıl|yıllık|yil|years?|yrs)\s*(deneyim|tecrübe|experience)\b",
    re.IGNORECASE,
)
EMAIL_RULE = re.compile(r"\b[\w.+\-]+@[\w\-]+\.[\w.\-]+\b")
PHONE_RULE = re.compile(r"(?:\+90|0)?[\s\-.]?\(?\d{3}\)?[\s\-.]?\d{3}[\s\-.]?\d{2}[\s\-.]?\d{2}")
LINKEDIN_RULE = re.compile(r"linkedin\.com/", re.IGNORECASE)
CERT_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("PMP", re.compile(r"\bPMP\b")),
    ("ISTQB", re.compile(r"\bISTQB\b", re.IGNORECASE)),
    ("AWS Certified", re.compile(r"\bAWS Certified\b", re.IGNORECASE)),
    ("CKAD", re.compile(r"\bCKAD\b")),
    ("PSM", re.compile(r"\bPSM\b")),
    ("SAP Certified", re.compile(r"\bSAP Certified\b", re.IGNORECASE)),
)

METHOD_NOTE = (
    "Bu çözümleme kural tabanlıdır. Başlık veya açık ifade bulunmayan bir bilgi "
    "null bırakılır ve tahmin edilmez."
)


def _lines(text: str) -> list[str]:
    return [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]


def detect_sections(text: str) -> dict[str, dict[str, object]]:
    """Detect standard headings without returning the section body."""
    found: dict[str, dict[str, object]] = {
        key: {"detected": False, "heading": None} for key in SECTION_RULES
    }
    for line in _lines(text):
        if not line or len(line) > 80:
            continue
        normalized = lowercase_bilingual(line)
        for key, pattern in SECTION_RULES.items():
            if found[key]["detected"]:
                continue
            if pattern.search(normalized):
                found[key] = {"detected": True, "heading": line[:80]}
    return found


def explicit_degrees(text: str) -> list[str]:
    """Return degree labels that are literally present."""
    normalized = lowercase_bilingual(text)
    return [label for label, pattern in DEGREE_RULES if pattern.search(normalized)]


def explicit_experience(text: str) -> list[str]:
    """Return experience phrases that include both a number and an experience word."""
    return [match.group(0) for match in EXPERIENCE_RULE.finditer(lowercase_bilingual(text))]


def explicit_certifications(text: str) -> list[str]:
    """Return certification names that appear verbatim."""
    return [label for label, pattern in CERT_RULES if pattern.search(text)]


def readability(text: str) -> dict[str, float | int]:
    """Summarize whether the extracted text looks readable. No raw text is returned."""
    characters = len(text)
    words = re.findall(r"\w+", text, flags=re.UNICODE)
    lines = [line for line in _lines(text) if line]
    letters = sum(1 for char in text if char.isalpha())
    specials = sum(1 for char in text if not char.isalnum() and not char.isspace())
    long_lines = sum(1 for line in lines if len(line) > 240)
    return {
        "character_count": characters,
        "word_count": len(words),
        "line_count": len(lines),
        "letter_ratio": round(letters / characters, 3) if characters else 0.0,
        "special_character_ratio": round(specials / characters, 3) if characters else 0.0,
        "long_line_count": long_lines,
    }


def contact_presence(text: str) -> dict[str, bool]:
    """Report whether contact patterns exist without returning their values."""
    return {
        "email_present": EMAIL_RULE.search(text) is not None,
        "phone_present": PHONE_RULE.search(text) is not None,
        "linkedin_present": LINKEDIN_RULE.search(text) is not None,
    }


def resume_recommendations(
    sections: dict[str, dict[str, object]],
    contact: dict[str, bool],
    skills: list[str],
    readability_report: dict[str, float | int],
) -> list[str]:
    """Recommend changes supported by missing headings or weak readability."""
    advice: list[str] = []
    labels = {
        "experience": "deneyim",
        "education": "eğitim",
        "skills": "teknik beceriler",
        "projects": "projeler",
        "certifications": "sertifikalar",
        "languages": "diller",
    }
    for key, label in labels.items():
        if not sections[key]["detected"]:
            advice.append(
                f"{label.capitalize()} bölümü ayrı bir başlıkla bulunamadı. "
                "Varsa bu bilgiyi standart bir başlık altında yazmayı değerlendirebilirsiniz."
            )
    if not contact["email_present"] and not contact["phone_present"]:
        advice.append(
            "E-posta veya telefon deseni tespit edilemedi. İletişim bilgisini "
            "metin olarak seçilebilir biçimde eklemeyi değerlendirebilirsiniz."
        )
    if not skills:
        advice.append(
            "Katalogdaki teknik becerilerden hiçbiri tespit edilemedi. "
            "Kullandığınız araçları yaygın adlarıyla yazmak eşleşmeyi okunur kılar. "
            "Bu, listelenmeyen bir beceriye sahip olmadığınız anlamına gelmez."
        )
    if float(readability_report["special_character_ratio"]) > 0.25:
        advice.append(
            "Metinde harf ve rakam dışındaki karakter oranı yüksek. Sütun, simge "
            "veya tablo düzeni metin çıkarmayı zorlaştırıyor olabilir."
        )
    if int(readability_report["word_count"]) < 40:
        advice.append("Çıkarılan metin çok kısa. Deneyim ve beceriler ayrı cümlelerle yazılabilir.")
    advice.append(METHOD_NOTE)
    return advice


def analyze_resume_text(text: str, page_count: int | None = None) -> dict[str, object]:
    """Build a privacy-preserving resume profile from an already extracted text layer."""
    from services.ats_analyzer import evaluate_ats

    sections = detect_sections(text)
    skills = extract_skills(text)
    degrees = explicit_degrees(text)
    experience = explicit_experience(text)
    certifications = explicit_certifications(text)
    contact = contact_presence(text)
    reading = readability(text)
    present = [key for key, value in sections.items() if value["detected"]]
    missing = [key for key, value in sections.items() if not value["detected"]]
    profile = {
        "method": "rule-based",
        "page_count": page_count,
        "sections": sections,
        "education": {
            "section_detected": bool(sections["education"]["detected"]),
            "explicit_levels": degrees,
            "highest_level": degrees[0] if degrees else None,
        },
        "experience": {
            "section_detected": bool(sections["experience"]["detected"]),
            "explicit_phrases": experience,
            "years": None,
        },
        "technical_skills": skills,
        "skill_categories": categorize_skills(skills),
        "skill_frequencies": skill_frequencies(text),
        "projects_detected": bool(sections["projects"]["detected"]),
        "certifications_detected": bool(sections["certifications"]["detected"]) or bool(certifications),
        "explicit_certifications": certifications,
        "languages_detected": bool(sections["languages"]["detected"]),
        "contact": contact,
        "readability": reading,
        "completeness": {"present_sections": present, "missing_sections": missing},
        "recommendations": resume_recommendations(sections, contact, skills, reading),
        "warnings": [
            "Bölüm ve nitelik alanları yalnızca açık başlık veya ifadeye dayanır. "
            "Bulunamayan bir alan, o bilginin olmadığı anlamına gelmez."
        ],
    }
    if experience:
        numbers = [int(item) for item in re.findall(r"\d{1,2}", " ".join(experience))]
        profile["experience"] = {
            "section_detected": bool(sections["experience"]["detected"]),
            "explicit_phrases": experience,
            "years": numbers[0] if len(numbers) == 1 else None,
        }
    profile["ats"] = evaluate_ats(text, page_count)
    return profile
