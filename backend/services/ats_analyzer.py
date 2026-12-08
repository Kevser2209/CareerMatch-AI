"""Heuristic formatting checks for extracted resume text.

The score describes text extraction and heading coverage. It is not an ATS
vendor certification and it is not a hiring probability.
"""

from __future__ import annotations

from services.recommendation_engine import round_score
from services.resume_analyzer import contact_presence, detect_sections, readability

DISCLAIMER = (
    "Biçim skoru sezgisel bir metin okunabilirliği kontrolüdür. Belirli bir "
    "ATS ürünüyle uyumluluk veya işe alım olasılığı göstermez."
)


def evaluate_ats(text: str, page_count: int | None = None) -> dict[str, object]:
    """Score extractable structure using transparent pass/fail checks."""
    sections = detect_sections(text)
    contact = contact_presence(text)
    reading = readability(text)
    words = int(reading["word_count"])
    specials = float(reading["special_character_ratio"])
    checks = [
        {
            "id": "extractable_text",
            "label": "Seçilebilir metin çıkarılabildi",
            "passed": words >= 40,
            "detail": "Metin katmanında en az 40 sözcük aranır.",
        },
        {
            "id": "document_length",
            "label": "Belge uzunluğu makul aralıkta",
            "passed": page_count is None or 1 <= page_count <= 3,
            "detail": "Sayfa sayısı biliniyorsa 1 ile 3 arası beklenir. Bilinmiyorsa kontrol nötr geçer.",
        },
        {
            "id": "experience_heading",
            "label": "Deneyim başlığı var",
            "passed": bool(sections["experience"]["detected"]),
            "detail": "Deneyim, iş deneyimi veya experience başlığı aranır.",
        },
        {
            "id": "education_heading",
            "label": "Eğitim başlığı var",
            "passed": bool(sections["education"]["detected"]),
            "detail": "Eğitim veya education başlığı aranır.",
        },
        {
            "id": "skills_heading",
            "label": "Beceri başlığı var",
            "passed": bool(sections["skills"]["detected"]),
            "detail": "Yetenekler, teknik beceriler veya skills başlığı aranır.",
        },
        {
            "id": "contact_present",
            "label": "İletişim deseni var",
            "passed": contact["email_present"] or contact["phone_present"],
            "detail": "E-posta veya telefon deseni aranır. Değer yanıtta gösterilmez.",
        },
        {
            "id": "special_characters",
            "label": "Özel karakter oranı yüksek değil",
            "passed": specials <= 0.2,
            "detail": "Harf ve rakam dışındaki karakterlerin oranı %20 altında olmalıdır.",
        },
        {
            "id": "layout_lines",
            "label": "Aşırı uzun satır yok",
            "passed": int(reading["long_line_count"]) == 0,
            "detail": "240 karakterden uzun satır, sütun veya tablo kaynaklı birleştirme işareti olabilir.",
        },
    ]
    if page_count is None:
        checks[1]["passed"] = True
        checks[1]["detail"] = "Sayfa sayısı iletilmediği için uzunluk kontrolü uygulanmadı."
    passed = [item for item in checks if item["passed"]]
    warnings = [
        f"{item['label']}: {item['detail']}"
        for item in checks
        if not item["passed"]
    ]
    suggestions = []
    if not checks[0]["passed"]:
        suggestions.append("Metin katmanı zayıf. Taranmış görüntü yerine seçilebilir PDF kullanın.")
    if warnings:
        suggestions.append("Eksik başlıkları ve iletişim desenini sade, tek sütunlu bir düzende ekleyin.")
    else:
        suggestions.append("Kontrol edilen başlık ve okunabilirlik koşulları sağlanıyor.")
    score = round_score(len(passed) / len(checks) * 100.0)
    return {
        "disclaimer": DISCLAIMER,
        "formatting_score": score,
        "checks": checks,
        "passed_checks": [item["id"] for item in passed],
        "warnings": warnings,
        "suggestions": suggestions,
    }
