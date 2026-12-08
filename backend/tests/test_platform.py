"""Checks for CareerMatch AI 2.0 services. Fixtures are synthetic."""

from __future__ import annotations

import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pymupdf
from fastapi import HTTPException

from main import analyze_job, analyze_resume, compare_job_postings, interview_questions
from schemas import InterviewRequest
from services.ats_analyzer import evaluate_ats
from services.comparison_engine import compare_jobs
from services.interview_engine import generate_questions
from services.job_analyzer import analyze_job_match, classify_job_skills
from services.recommendation_engine import build_analysis, round_score
from services.report_engine import (
    render_comparison_csv,
    render_comparison_pdf,
    render_match_pdf,
    render_resume_pdf,
    sanitize_csv_cell,
)
from services.resume_analyzer import analyze_resume_text, detect_sections
from services.semantic_analyzer import (
    MSG_DISABLED,
    MSG_FAILED,
    MSG_UNAVAILABLE,
    MODEL_NAME,
    SemanticAssessment,
    chunk_text,
    reset_semantic_state,
    semantic_similarity,
)
from services.skill_analyzer import catalog_skills, extract_skills
import services.semantic_analyzer as semantic_module

FONT_PATH = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
MARKER = "ZZQUNIQUECVTOKEN99"
EMAIL = "synthetic.person@example.com"
_LOAD_BLOCK = None


def setUpModule() -> None:
    """Keep the default suite off the network and off the real weight file."""
    global _LOAD_BLOCK
    os.environ["CAREERMATCH_SEMANTIC"] = "0"
    reset_semantic_state()
    _LOAD_BLOCK = patch(
        "services.semantic_analyzer._load_model",
        side_effect=RuntimeError("unit tests must not load the semantic model"),
    )
    _LOAD_BLOCK.start()


def tearDownModule() -> None:
    if _LOAD_BLOCK is not None:
        _LOAD_BLOCK.stop()
    os.environ.pop("CAREERMATCH_SEMANTIC", None)
    reset_semantic_state()


def make_pdf(text: str) -> bytes:
    document = pymupdf.open()
    try:
        page = document.new_page()
        font_name = "helv"
        if any(char in text for char in "çğıöşüÇĞİÖŞÜıİ") and FONT_PATH.exists():
            page.insert_font(fontname="tr", fontfile=str(FONT_PATH))
            font_name = "tr"
        y = 72
        for line in text.split("\n"):
            page.insert_text((72, y), line, fontname=font_name, fontsize=11)
            y += 16
        return document.tobytes()
    finally:
        document.close()


class SemanticTests(unittest.TestCase):
    def tearDown(self) -> None:
        os.environ["CAREERMATCH_SEMANTIC"] = "0"
        reset_semantic_state()

    def _enable_stub(self) -> None:
        os.environ["CAREERMATCH_SEMANTIC"] = "auto"
        reset_semantic_state()

    def test_fallback_does_not_invent_a_score(self) -> None:
        self._enable_stub()
        semantic_module._error = "Forced"
        result = semantic_similarity("Python FastAPI geliştiricisi", "Python FastAPI geliştiricisi")
        self.assertIsNone(result.score)
        self.assertEqual(result.method, "tf-idf")
        self.assertEqual(result.warning, MSG_UNAVAILABLE)

    def test_disable_flag_overrides_a_cached_model(self) -> None:
        self._enable_stub()

        class Same:
            def encode(self, texts, show_progress_bar=False):
                del texts, show_progress_bar
                return [[1.0, 0.0]]

        semantic_module._model = Same()
        os.environ["CAREERMATCH_SEMANTIC"] = "0"
        result = semantic_similarity("Python FastAPI geliştiricisi", "Python FastAPI geliştiricisi")
        self.assertIsNone(result.score)
        self.assertEqual(result.method, "tf-idf")
        self.assertEqual(result.warning, MSG_DISABLED)

    def test_identical_vectors_score_100_and_opposite_vectors_score_0(self) -> None:
        class Same:
            def encode(self, texts, show_progress_bar=False):
                del show_progress_bar
                return [[1.0, 0.0] for _ in texts]

        class Opposite:
            def encode(self, texts, show_progress_bar=False):
                del show_progress_bar
                return [[1.0, 0.0] if "left-side" in text else [-1.0, 0.0] for text in texts]

        self._enable_stub()
        semantic_module._model = Same()
        same = semantic_similarity("alpha beta", "alpha beta")
        self.assertEqual(same.score, 100.0)
        self.assertEqual(same.method, MODEL_NAME)
        self.assertIsNone(same.warning)

        semantic_module._model = Opposite()
        opposite = semantic_similarity("left-side text", "right-side text")
        self.assertEqual(opposite.score, 0.0)
        self.assertEqual(opposite.method, MODEL_NAME)

    def test_failed_model_returns_null(self) -> None:
        class Broken:
            def encode(self, texts, show_progress_bar=False):
                del texts, show_progress_bar
                raise RuntimeError("device failed")

        self._enable_stub()
        semantic_module._model = Broken()
        result = semantic_similarity("Python", "Python")
        self.assertIsNone(result.score)
        self.assertEqual(result.method, "tf-idf")
        self.assertEqual(result.warning, MSG_FAILED)

    def test_chunks_cover_long_text_without_dropping_the_start(self) -> None:
        text = "Python. " * 200
        chunks = chunk_text(text)
        self.assertGreater(len(chunks), 1)
        self.assertLessEqual(len(chunks), 16)
        self.assertTrue(chunks[0].startswith("Python"))


class CatalogTests(unittest.TestCase):
    def test_catalog_has_500_skills_and_requested_categories(self) -> None:
        skills = catalog_skills()
        categories = {skill.category for skill in skills}
        self.assertGreaterEqual(len(skills), 500)
        self.assertEqual(len(skills), len({skill.name for skill in skills}))
        required = {
            "Programming languages",
            "Frontend development",
            "Backend development",
            "Machine learning",
            "Deep learning",
            "NLP",
            "Computer vision",
            "Data science",
            "Data engineering",
            "Databases",
            "Cloud computing",
            "Cybersecurity",
            "SAP and ABAP",
            "ERP systems",
            "Project management",
            "Software testing",
            "Professional skills",
            "Artificial Intelligence",
            "DevOps",
            "Business Analysis",
        }
        self.assertTrue(required <= categories)

    def test_turkish_heading_and_existing_aliases_still_resolve(self) -> None:
        sections = detect_sections("İŞ DENEYİMİ\nPython geliştirici\nEĞİTİM\nLisans")
        self.assertTrue(sections["experience"]["detected"])
        self.assertTrue(sections["education"]["detected"])
        self.assertEqual(extract_skills("javascript"), ["JavaScript"])


class ResumeAndAtsTests(unittest.TestCase):
    def test_sections_are_evidence_based_and_hide_contact_values(self) -> None:
        text = "\n".join(
            [
                "İletişim",
                EMAIL,
                "+90 532 000 00 00",
                "Deneyim",
                "5 yıl deneyim Python ve FastAPI geliştirdim.",
                "Eğitim",
                "Lisans",
                "Teknik beceriler",
                "SQL",
                "Projeler",
                "Sertifikalar",
                "PMP",
                "Diller",
                MARKER,
            ]
        )
        profile = analyze_resume_text(text, page_count=1)
        dumped = json.dumps(profile, ensure_ascii=False, default=str)
        self.assertNotIn(EMAIL, dumped)
        self.assertNotIn("532 000 00 00", dumped)
        self.assertNotIn(MARKER, dumped)
        self.assertNotIn("resume_text", dumped)
        self.assertTrue(profile["contact"]["email_present"])
        self.assertTrue(profile["contact"]["phone_present"])
        self.assertTrue(profile["sections"]["projects"]["detected"])
        self.assertTrue(profile["sections"]["languages"]["detected"])
        self.assertEqual(profile["education"]["explicit_levels"], ["lisans"])
        self.assertEqual(profile["experience"]["years"], 5)
        self.assertIn("PMP", profile["explicit_certifications"])
        self.assertIn("Python", profile["technical_skills"])
        self.assertIsNone(analyze_resume_text("Kısa not.")["education"]["highest_level"])

    def test_ats_score_is_a_bounded_heuristic(self) -> None:
        report = evaluate_ats(
            "\n".join(
                [
                    "Deneyim",
                    "Python servisleri geliştirdim ve yayınladım.",
                    "Eğitim",
                    "Lisans",
                    "Teknik beceriler",
                    "SQL",
                    "synthetic.person@example.com",
                ]
            ),
            page_count=2,
        )
        self.assertGreaterEqual(report["formatting_score"], 0)
        self.assertLessEqual(report["formatting_score"], 100)
        self.assertIn("experience_heading", report["passed_checks"])
        self.assertIn("ATS", report["disclaimer"])
        self.assertNotIn("işe alım olasılığı gösterir", report["disclaimer"])
        weak = evaluate_ats("???", page_count=12)
        self.assertIn("extractable_text", [item["id"] for item in weak["checks"] if not item["passed"]])


class JobRequirementTests(unittest.TestCase):
    def test_required_and_preferred_need_explicit_language(self) -> None:
        job = "Python bilgisi zorunludur. SQL tercihen kullanılır. Docker projelerde geçebilir."
        groups = classify_job_skills(job)
        self.assertEqual(groups["required"], ["Python"])
        self.assertEqual(groups["preferred"], ["SQL"])
        self.assertEqual(groups["uncertain"], ["Docker"])
        self.assertNotIn("Java", classify_job_skills("JavaScript bilgisi zorunludur.")["required"])

    def _assert_overlap_contract(self, match: dict, base) -> None:
        self.assertEqual(match["analysis"].overall_score, base.overall_score)
        self.assertEqual(match["analysis"].textual_similarity, base.textual_similarity)
        self.assertEqual(match["analysis"].skill_match_score, base.skill_match_score)
        self.assertIn("Python", match["undetected_requirements"])
        self.assertIn("3 yıl deneyim", " ".join(match["experience_requirements"]))
        self.assertEqual(match["education_requirements"], ["lisans"])
        self.assertTrue(match["learning_plan"])
        self.assertEqual(match["learning_plan"][0]["method"], "rule-based")
        self.assertNotIn("http", json.dumps(match["learning_plan"]))
        notes = " ".join(match["method_notes"])
        self.assertIn("anlamına gelmez", notes)
        self.assertIn("Anlamsal skor bu formüle katılmaz", notes)

    def test_advanced_match_preserves_overall_score_and_does_not_claim_absence(self) -> None:
        resume = "SQL ve Docker kullandım."
        job = "Python bilgisi zorunludur. En az 3 yıl deneyim aranır. Lisans mezunu."
        os.environ["CAREERMATCH_SEMANTIC"] = "0"
        reset_semantic_state()
        match = analyze_job_match(resume, job, company="Kuzey", position="Geliştirici")
        base = build_analysis(resume, job, company="Kuzey", position="Geliştirici")
        self._assert_overlap_contract(match, base)
        self.assertIsNone(match["semantic_similarity"])
        self.assertEqual(match["similarity_method"], "tf-idf")
        self.assertEqual(match["semantic_warning"], MSG_DISABLED)
        self.assertIn(MSG_DISABLED, match["method_notes"])

    def test_available_semantic_score_stays_out_of_overall(self) -> None:
        resume = "SQL ve Docker kullandım."
        job = "Python bilgisi zorunludur. En az 3 yıl deneyim aranır. Lisans mezunu."
        observed: list[tuple[str, str]] = []

        def fake_semantic(left: str, right: str) -> SemanticAssessment:
            observed.append((left, right))
            return SemanticAssessment(score=81.24, method=MODEL_NAME, warning=None)

        match = analyze_job_match(
            resume,
            job,
            company="Kuzey",
            position="Geliştirici",
            semantic_fn=fake_semantic,
        )
        base = build_analysis(resume, job, company="Kuzey", position="Geliştirici")
        self._assert_overlap_contract(match, base)
        self.assertEqual(observed, [(resume, job)])
        self.assertEqual(match["semantic_similarity"], round_score(81.24))
        self.assertEqual(match["similarity_method"], MODEL_NAME)
        self.assertIsNone(match["semantic_warning"])
        self.assertNotIn("üretilmedi", " ".join(match["method_notes"]))


class ComparisonTests(unittest.TestCase):
    def test_ranking_and_shared_skills(self) -> None:
        resume = "Python SQL"
        jobs = [
            {
                "job_description": "Python bilgisi zorunludur. SQL gereklidir.",
                "company": "A",
                "position": "Bir",
            },
            {
                "job_description": "Python bilgisi zorunludur. SAP ABAP zorunludur.",
                "company": "B",
                "position": "İki",
            },
        ]
        result = compare_jobs(resume, jobs)
        self.assertEqual(result["results"][0]["rank"], 1)
        self.assertGreaterEqual(
            result["results"][0]["match"]["analysis"].overall_score,
            result["results"][1]["match"]["analysis"].overall_score,
        )
        self.assertIn("Python", result["common_requested_skills"])
        self.assertTrue(any(row["skill"] == "SAP" for row in result["frequent_undetected_skills"]))
        self.assertEqual(result["development_priorities"][0]["method"], "rule-based")
        with self.assertRaises(ValueError):
            compare_jobs(resume, jobs[:1])


class InterviewTests(unittest.TestCase):
    def test_questions_come_from_the_bank(self) -> None:
        result = generate_questions(
            position="Python geliştirici",
            skills=["FastAPI", "SQL"],
            difficulty="medium",
            limit=4,
        )
        self.assertEqual(result["method"], "template-based")
        self.assertIn("Python", result["matched_categories"])
        self.assertIn("FastAPI", result["matched_categories"])
        self.assertLessEqual(len(result["questions"]), 4)
        self.assertTrue(all(item["expected_topics"] for item in result["questions"]))
        unknown = generate_questions(position=None, skills=[], difficulty="all", limit=3)
        self.assertTrue(unknown["questions"])
        self.assertTrue(all(item["type"] != "technical" for item in unknown["questions"]))


class ReportTests(unittest.TestCase):
    def test_pdf_contains_turkish_and_not_the_resume_body(self) -> None:
        if not FONT_PATH.exists():
            self.skipTest("Arial font is required for Turkish PDF text")
        profile = analyze_resume_text(
            "\n".join(["Deneyim", "Python", "Eğitim", "Lisans", "Teknik beceriler", "SQL", EMAIL]),
            page_count=1,
        )
        payload = render_resume_pdf(profile)
        self.assertTrue(payload.startswith(b"%PDF-"))
        document = pymupdf.open(stream=payload, filetype="pdf")
        try:
            extracted = "".join(page.get_text("text") for page in document)
        finally:
            document.close()
        self.assertIn("Özgeçmiş", extracted)
        self.assertIn("Biçim skoru", extracted)
        self.assertNotIn(EMAIL, extracted)

    def test_csv_neutralizes_formulas(self) -> None:
        self.assertEqual(sanitize_csv_cell("=HYPERLINK()"), "'=HYPERLINK()")
        self.assertEqual(sanitize_csv_cell("+90"), "'+90")
        self.assertEqual(sanitize_csv_cell("@cmd"), "'@cmd")
        resume = "Python"
        comparison = compare_jobs(
            resume,
            [
                {"job_description": "Python bilgisi zorunludur.", "company": "=HYPERLINK()", "position": "A"},
                {"job_description": "SQL gereklidir.", "company": "B", "position": "-Not"},
            ],
        )
        csv_text = render_comparison_csv(comparison).decode("utf-8")
        self.assertIn("'=HYPERLINK()", csv_text)
        self.assertNotIn("\n=HYPERLINK", csv_text)
        self.assertIn("'-Not", csv_text)

    def _pages(self, payload: bytes) -> list[str]:
        document = pymupdf.open(stream=payload, filetype="pdf")
        try:
            pages: list[str] = []
            for page in document:
                pages.append(page.get_text("text"))
                rect = page.rect
                self.assertGreater(len(page.get_text("text").strip()), 40)
                for block in page.get_text("dict")["blocks"]:
                    if block.get("type") != 0:
                        continue
                    x0, y0, x1, y1 = block["bbox"]
                    self.assertGreaterEqual(x0, -2)
                    self.assertGreaterEqual(y0, -2)
                    self.assertLessEqual(x1, rect.width + 2)
                    self.assertLessEqual(y1, rect.height + 2)
                for drawing in page.get_drawings():
                    box = drawing.get("rect")
                    if box is None:
                        continue
                    self.assertGreaterEqual(box.x0, -2)
                    self.assertGreaterEqual(box.y0, -2)
                    self.assertLessEqual(box.x1, rect.width + 2)
                    self.assertLessEqual(box.y1, rect.height + 2)
            return pages
        finally:
            document.close()

    def test_resume_report_handles_empty_and_long_turkish_tables(self) -> None:
        if not FONT_PATH.exists():
            self.skipTest("Arial font is required for Turkish PDF text")
        empty = self._pages(render_resume_pdf(analyze_resume_text(" ")))
        empty_text = "".join(empty)
        self.assertIn("Katalogda teknik yetenek tespit edilmedi.", empty_text)
        self.assertIn("Oluşturulma", empty_text)
        self.assertIn("Sayfa 1", empty_text)
        self.assertNotIn(EMAIL, empty_text)
        profile = analyze_resume_text(
            "\n".join(["Deneyim", "Python geliştirme", "Eğitim", "Yüksek lisans", "Teknik beceriler", "SQL", EMAIL]),
            page_count=2,
        )
        skills = [f"Çağrı yeteneği {index:02d} ğüşöçı" for index in range(1, 46)]
        profile["technical_skills"] = skills
        profile["skill_categories"] = [{"category": "Uzun liste", "skills": skills}]
        profile["skill_frequencies"] = [
            {"skill": skill, "category": "Uzun liste", "count": 1} for skill in skills
        ]
        pages = self._pages(render_resume_pdf(profile))
        self.assertGreaterEqual(len(pages), 2)
        self.assertIn("Yetenekler", pages[1])
        self.assertIn("Çağrı yeteneği 40", "".join(pages))
        self.assertIn("ğüşöçı", "".join(pages))
        self.assertNotIn(EMAIL, "".join(pages))

    def test_match_report_keeps_missing_semantic_empty(self) -> None:
        if not FONT_PATH.exists():
            self.skipTest("Arial font is required for Turkish PDF text")
        resume = "SQL ve Docker kullandım. Python geliştirdim."
        job = "Python bilgisi zorunludur. En az 3 yıl deneyim aranır. Lisans mezunu."
        match = analyze_job_match(resume, job, company="Çağrı Öğüt", position="Kıdemli Geliştirici")
        self.assertIsNone(match["semantic_similarity"])
        overall = match["analysis"].overall_score
        pages = self._pages(render_match_pdf(match))
        text = "".join(pages)
        self.assertIn("Çağrı Öğüt", text)
        self.assertIn("Kıdemli Geliştirici", text)
        self.assertIn("Hesaplanamadı", text)
        self.assertIn("Anlamsal skor üretilmedi", text)
        self.assertIn(f"{overall:.1f}".replace(".", ","), text)
        self.assertIn("genel skora dahil edilmez", text)
        self.assertIn("Zorunlu gereksinimler", text)
        match["semantic_similarity"] = 81.2
        match["semantic_warning"] = None
        scored = "".join(self._pages(render_match_pdf(match)))
        self.assertIn("81,2", scored)
        self.assertEqual(match["analysis"].overall_score, overall)
        self.assertIn(f"{overall:.1f}".replace(".", ","), scored)

    def test_comparison_report_pages_matrix_and_missing_semantic(self) -> None:
        if not FONT_PATH.exists():
            self.skipTest("Arial font is required for Turkish PDF text")
        comparison = compare_jobs(
            "Python SQL Docker",
            [
                {
                    "job_description": "Python bilgisi zorunludur. SQL gereklidir.",
                    "company": "Çağrı",
                    "position": "Geliştirici",
                },
                {
                    "job_description": "SAP ABAP zorunludur. Python tercihen kullanılır.",
                    "company": "Öğüt",
                    "position": "Danışman",
                },
            ],
        )
        pages = self._pages(render_comparison_pdf(comparison))
        text = "".join(pages)
        self.assertIn("Çağrı", text)
        self.assertIn("Öğüt", text)
        self.assertIn("Hesaplanamadı", text)
        self.assertIn("Yetenek karşılaştırma matrisi", text)
        self.assertIn("İşe alım olasılığı değildir.", text)
        self.assertTrue(all(item["match"]["semantic_similarity"] is None for item in comparison["results"]))
        skills = [f"Matris {index:02d}" for index in range(1, 36)]
        for item in comparison["results"]:
            item["match"]["analysis"].job_skills = skills
            item["match"]["analysis"].missing_skills = skills
            item["match"]["analysis"].matched_skills = []
        long_pages = self._pages(render_comparison_pdf(comparison))
        self.assertGreaterEqual(len(long_pages), 2)
        self.assertIn("Yetenek", long_pages[1])
        self.assertIn("Matris 30", "".join(long_pages))


class ApiCompatibilityTests(unittest.IsolatedAsyncioTestCase):
    async def test_new_endpoints_hide_resume_text_and_reject_bad_batches(self) -> None:
        from fastapi import UploadFile

        resume = "\n".join(
            [
                "Deneyim",
                f"Python FastAPI {MARKER}",
                "Eğitim",
                "Lisans",
                "Teknik beceriler",
                "SQL",
                EMAIL,
            ]
        )
        upload = UploadFile(filename="cv.pdf", file=io.BytesIO(make_pdf(resume)))
        profile = await analyze_resume(upload)
        dumped = json.dumps(profile.model_dump(), ensure_ascii=False)
        self.assertNotIn(MARKER, dumped)
        self.assertNotIn(EMAIL, dumped)
        self.assertEqual(profile.method, "rule-based")

        upload = UploadFile(filename="cv.pdf", file=io.BytesIO(make_pdf(resume)))
        match = await analyze_job(
            upload,
            "Python bilgisi zorunludur. SQL tercihen kullanılır.",
            "Kuzey",
            "Geliştirici",
        )
        self.assertEqual(match.analysis.company, "Kuzey")
        self.assertIn("Python", match.matched_requirements)
        self.assertIn("SQL", match.preferred_skills)
        self.assertNotIn(MARKER, json.dumps(match.model_dump(), ensure_ascii=False))

        jobs = json.dumps(
            [
                {"job_description": "Python bilgisi zorunludur.", "company": "A", "position": "Bir"},
                {"job_description": "SQL gereklidir.", "company": "B", "position": "İki"},
            ]
        )
        upload = UploadFile(filename="cv.pdf", file=io.BytesIO(make_pdf(resume)))
        comparison = await compare_job_postings(upload, jobs)
        self.assertEqual(comparison.metrics.job_count, 2)
        self.assertEqual(len(comparison.results), 2)

        upload = UploadFile(filename="cv.pdf", file=io.BytesIO(make_pdf(resume)))
        with self.assertRaises(HTTPException) as caught:
            await compare_job_postings(upload, json.dumps([{"job_description": "Python"}]))
        self.assertEqual(caught.exception.status_code, 422)

        questions = interview_questions(
            InterviewRequest(position="SAP danışmanı", skills=["ABAP"], difficulty="easy", limit=2)
        )
        self.assertEqual(questions.method, "template-based")
        self.assertIn("SAP", questions.matched_categories)

    async def test_job_endpoint_reports_disabled_semantic_score(self) -> None:
        from fastapi import UploadFile

        os.environ["CAREERMATCH_SEMANTIC"] = "0"
        reset_semantic_state()
        resume = "\n".join(["Deneyim", "SQL ve Docker kullandım.", "Eğitim", "Lisans"])
        payload = make_pdf(resume)
        upload = UploadFile(filename="cv.pdf", file=io.BytesIO(payload))
        match = await analyze_job(
            upload,
            "Python bilgisi zorunludur. En az 3 yıl deneyim aranır. Lisans mezunu.",
            "Kuzey",
            "Geliştirici",
        )
        self.assertIsNone(match.semantic_similarity)
        self.assertEqual(match.similarity_method, "tf-idf")
        self.assertEqual(match.semantic_warning, MSG_DISABLED)
        from services.pdf_reader import extract_pdf_text

        job_text = "Python bilgisi zorunludur. En az 3 yıl deneyim aranır. Lisans mezunu."
        base = build_analysis(extract_pdf_text(payload), job_text, "Kuzey", "Geliştirici")
        self.assertEqual(match.analysis.overall_score, base.overall_score)
        self.assertEqual(match.analysis.textual_similarity, base.textual_similarity)
        self.assertEqual(match.analysis.skill_match_score, base.skill_match_score)


if __name__ == "__main__":
    unittest.main()
