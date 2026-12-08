"""Synthetic checks for scoring, skills, PDFs, and the analyze API.

Fixtures are generated in memory. They are not personal resumes.
"""

from __future__ import annotations

import asyncio
import io
import json
import socket
import sys
import threading
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pymupdf
from fastapi import HTTPException, UploadFile
from pydantic import ValidationError

from main import analyze, app, resolve_cors_origins
from schemas import AnalysisResponse
from services.nlp_analyzer import preprocess_text, textual_similarity
from services.pdf_reader import (
    MSG_CORRUPT,
    MSG_EMPTY_FILE,
    MSG_EMPTY_TEXT,
    MSG_ENCRYPTED,
    MSG_NOT_PDF,
    MSG_SCANNED,
    MSG_TOO_LARGE,
    MSG_TOO_MANY_PAGES,
    PdfValidationError,
    extract_pdf_text,
)
from services.recommendation_engine import (
    build_analysis,
    rounded_overall,
    round_score,
)
from services.skill_analyzer import catalog_skills, extract_skills

FONT_PATH = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
MARKER = "ZZQUNIQUECVTOKEN99"
PLAIN_JOB = (
    "Takım arkadaşlarıyla uyumlu, yazılı iletişimi açık ve sorumluluk sahibi "
    "bir kişi aranmaktadır."
)


def make_pdf(
    text: str = "",
    *,
    pages: int = 1,
    image: bool = False,
    encrypt: bool = False,
) -> bytes:
    """Build a small in-memory PDF for tests."""
    document = pymupdf.open()
    try:
        for index in range(pages):
            page = document.new_page()
            if text and index == 0:
                font_name = "helv"
                if any(char in text for char in "çğıöşüÇĞİÖŞÜıİ") and FONT_PATH.exists():
                    page.insert_font(fontname="tr", fontfile=str(FONT_PATH))
                    font_name = "tr"
                page.insert_text((72, 72), text, fontname=font_name, fontsize=12)
            if image and index == 0:
                pixmap = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 32, 32), 0)
                page.insert_image(pymupdf.Rect(72, 200, 140, 268), pixmap=pixmap)
        options: dict[str, object] = {}
        if encrypt:
            options = {
                "encryption": pymupdf.PDF_ENCRYPT_AES_256,
                "owner_pw": "owner-pass",
                "user_pw": "user-pass",
            }
        return document.tobytes(**options)
    finally:
        document.close()


def upload_from(payload: bytes, filename: str = "cv.pdf") -> UploadFile:
    return UploadFile(filename=filename, file=io.BytesIO(payload))


def encode_multipart(
    fields: dict[str, str],
    file_field: tuple[str, str, bytes, str] | None = None,
) -> tuple[bytes, str]:
    boundary = "----CareerMatchBoundary7"
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.append(f"--{boundary}\r\n".encode())
        chunks.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode())
        chunks.append(value.encode())
        chunks.append(b"\r\n")
    if file_field is not None:
        field_name, filename, payload, content_type = file_field
        chunks.append(f"--{boundary}\r\n".encode())
        chunks.append(
            (
                f'Content-Disposition: form-data; name="{field_name}"; '
                f'filename="{filename}"\r\n'
            ).encode()
        )
        chunks.append(f"Content-Type: {content_type}\r\n\r\n".encode())
        chunks.append(payload)
        chunks.append(b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode())
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


class RoundingTests(unittest.TestCase):
    def test_half_up_and_weights(self) -> None:
        self.assertEqual(round_score(2.25), 2.3)
        self.assertEqual(round_score(42.25), 42.3)
        self.assertEqual(round_score(100 / 3), 33.3)
        self.assertEqual(rounded_overall(100, 0), 70.0)
        self.assertEqual(rounded_overall(0, 100), 30.0)
        self.assertEqual(rounded_overall(100, 100), 100.0)
        self.assertEqual(rounded_overall(100 / 3, 0), 23.3)
        self.assertEqual(rounded_overall(None, 42.25), 42.3)
        self.assertEqual(rounded_overall(50, 80), 59.0)


class TextualSimilarityTests(unittest.TestCase):
    def test_exact_match_is_100(self) -> None:
        score, warnings = textual_similarity(
            "Python Django PostgreSQL",
            "Python Django PostgreSQL",
        )
        self.assertEqual(score, 100.0)
        self.assertEqual(warnings, [])

    def test_unrelated_texts_are_zero(self) -> None:
        english, _ = textual_similarity("Python Django PostgreSQL", "SAP ABAP Fiori")
        turkish, _ = textual_similarity(
            "Aşçı mutfakta taze yemek pişirir",
            "Kubernetes kümesinde konteyner imajı yayınlanır",
        )
        self.assertEqual(english, 0.0)
        self.assertEqual(turkish, 0.0)

    def test_turkish_characters_match_after_normalization(self) -> None:
        pairs = [
            ("İstanbul'da Python", "istanbul'da python"),
            ("Işık", "ışık"),
            ("DOĞAL DİL İŞLEME", "doğal dil işleme"),
            ("I\u0307stanbul", "istanbul"),
            ("İŞ ANALİZİ", "iş analizi"),
        ]
        for left, right in pairs:
            score, warnings = textual_similarity(left, right)
            self.assertEqual(score, 100.0, msg=f"{left!r} vs {right!r}")
            self.assertEqual(warnings, [])

    def test_empty_and_invalid_input(self) -> None:
        empty_score, empty_warnings = textual_similarity("   ", "!!!")
        self.assertEqual(empty_score, 0.0)
        self.assertTrue(empty_warnings)

        invalid_score, invalid_warnings = textual_similarity(None, "Python")  # type: ignore[arg-type]
        self.assertEqual(invalid_score, 0.0)
        self.assertTrue(invalid_warnings)
        self.assertEqual(preprocess_text(""), "")


class SkillTests(unittest.TestCase):
    def test_catalog_covers_required_domains(self) -> None:
        skills = catalog_skills()
        names = {skill.name for skill in skills}
        self.assertGreaterEqual(len(skills), 150)
        required = {
            "Python",
            "Artificial Intelligence",
            "Machine Learning",
            "Natural Language Processing",
            "Deep Learning",
            "Data Science",
            "C",
            "C++",
            "C#",
            ".NET",
            "Node.js",
            "SAP",
            "ABAP",
            "ERP",
            "Business Analysis",
            "Docker",
            "Kubernetes",
            "Amazon Web Services",
            "PostgreSQL",
            "FastAPI",
        }
        self.assertTrue(required <= names)

    def test_every_alias_detects_its_canonical_skill(self) -> None:
        for skill in catalog_skills():
            for alias in skill.aliases:
                found = extract_skills(alias)
                self.assertIn(skill.name, found, msg=alias)
                self.assertEqual(len(found), len(set(found)))

    def test_aliases_and_false_friends(self) -> None:
        self.assertEqual(extract_skills("javascript"), ["JavaScript"])
        self.assertEqual(extract_skills("java script"), ["JavaScript"])
        self.assertEqual(extract_skills("js"), ["JavaScript"])
        self.assertEqual(extract_skills("json"), [])
        self.assertEqual(extract_skills("javascript and java"), ["JavaScript", "Java"])
        self.assertNotIn("Java", extract_skills("javascript"))

        self.assertEqual(extract_skills("c++"), ["C++"])
        self.assertEqual(extract_skills("cpp"), ["C++"])
        self.assertEqual(extract_skills("c plus plus"), ["C++"])
        self.assertEqual(extract_skills("c#"), ["C#"])
        self.assertEqual(extract_skills("csharp"), ["C#"])
        self.assertEqual(extract_skills("c sharp"), ["C#"])
        self.assertEqual(extract_skills("C, C++ and C#"), ["C", "C++", "C#"])
        self.assertNotIn("C", extract_skills("c++"))
        self.assertNotIn("C", extract_skills("c#"))

        self.assertEqual(extract_skills("node.js"), ["Node.js"])
        self.assertEqual(extract_skills("nodejs"), ["Node.js"])
        self.assertNotIn("JavaScript", extract_skills("node.js"))
        self.assertEqual(extract_skills("dotnet"), [".NET"])
        self.assertEqual(extract_skills(".NET"), [".NET"])
        self.assertEqual(extract_skills("asp.net"), ["ASP.NET"])
        self.assertEqual(extract_skills("ASP.NET and .NET"), ["ASP.NET", ".NET"])
        self.assertNotIn(".NET", extract_skills("asp.net"))

        self.assertEqual(extract_skills("good google golang"), ["Go"])
        self.assertEqual(extract_skills("github"), ["GitHub"])
        self.assertNotIn("Git", extract_skills("github"))
        self.assertEqual(extract_skills("mysql"), ["MySQL"])
        self.assertNotIn("SQL", extract_skills("mysql"))
        self.assertEqual(extract_skills("postgresql"), ["PostgreSQL"])
        self.assertNotIn("SQL", extract_skills("postgresql"))
        self.assertEqual(extract_skills("objective c"), ["Objective-C"])
        self.assertNotIn("C", extract_skills("objective c"))
        self.assertEqual(extract_skills("I know C and Objective-C"), ["C", "Objective-C"])

    def test_turkish_skill_aliases(self) -> None:
        self.assertEqual(
            extract_skills("Makine öğrenmesi ve doğal dil işleme ile Python"),
            ["Machine Learning", "Natural Language Processing", "Python"],
        )
        self.assertEqual(extract_skills("yapay zeka"), ["Artificial Intelligence"])
        self.assertEqual(extract_skills("iş analizi"), ["Business Analysis"])
        self.assertEqual(extract_skills("sap mm ve abap"), ["SAP", "SAP MM", "ABAP"])

    def test_empty_text_has_no_skills(self) -> None:
        self.assertEqual(extract_skills(""), [])
        self.assertEqual(extract_skills("   "), [])
        self.assertEqual(extract_skills(None), [])  # type: ignore[arg-type]


class ScoringTests(unittest.TestCase):
    def test_exact_match_scores_100(self) -> None:
        text = "Python Django PostgreSQL"
        result = build_analysis(text, text, company="Acme", position="Backend Developer")
        self.assertEqual(result.overall_score, 100.0)
        self.assertEqual(result.textual_similarity, 100.0)
        self.assertEqual(result.skill_match_score, 100.0)
        self.assertEqual(result.matched_skills, ["Python", "Django", "PostgreSQL"])
        self.assertEqual(result.missing_skills, [])
        self.assertEqual(result.additional_skills, [])
        self.assertEqual(result.company, "Acme")
        self.assertEqual(result.position, "Backend Developer")
        self.assertTrue(any("sezgisel" in warning for warning in result.warnings))
        self.assertTrue(any("%70" in warning and "%30" in warning for warning in result.warnings))

    def test_unrelated_texts_score_zero(self) -> None:
        result = build_analysis("Python", "SAP ABAP")
        self.assertEqual(result.textual_similarity, 0.0)
        self.assertEqual(result.skill_match_score, 0.0)
        self.assertEqual(result.overall_score, 0.0)
        self.assertEqual(result.matched_skills, [])
        self.assertEqual(result.missing_skills, ["SAP", "ABAP"])
        self.assertEqual(result.additional_skills, ["Python"])
        joined = " ".join(result.recommendations)
        self.assertIn("SAP", joined)
        self.assertIn("ABAP", joined)
        self.assertIn("kesinlikle yoktur anlamına gelmez", joined)
        self.assertNotIn("sahip değilsiniz", joined.lower())
        self.assertNotIn("bilmiyorsunuz", joined.lower())

    def test_partial_coverage_uses_unrounded_weights(self) -> None:
        resume = "Python Django Pandas"
        job = "Python Django Flask FastAPI"
        raw, warnings = textual_similarity(resume, job)
        result = build_analysis(resume, job)
        self.assertEqual(warnings, [])
        self.assertEqual(result.resume_skills, ["Python", "Django", "Pandas"])
        self.assertEqual(result.job_skills, ["Python", "Django", "Flask", "FastAPI"])
        self.assertEqual(result.matched_skills, ["Python", "Django"])
        self.assertEqual(result.missing_skills, ["Flask", "FastAPI"])
        self.assertEqual(result.additional_skills, ["Pandas"])
        self.assertEqual(result.skill_match_score, 50.0)
        self.assertEqual(result.textual_similarity, round_score(raw))
        self.assertEqual(result.overall_score, rounded_overall(50.0, raw))
        self.assertGreater(raw, 0.0)
        self.assertLess(raw, 100.0)

        third = build_analysis("Python", "Python Flask Django")
        third_raw, _ = textual_similarity("Python", "Python Flask Django")
        self.assertEqual(third.skill_match_score, 33.3)
        self.assertEqual(third.overall_score, rounded_overall(100 / 3, third_raw))

    def test_no_detected_job_skills_uses_textual_similarity(self) -> None:
        self.assertEqual(extract_skills(PLAIN_JOB), [])
        result = build_analysis(PLAIN_JOB, PLAIN_JOB)
        self.assertIsNone(result.skill_match_score)
        self.assertEqual(result.textual_similarity, 100.0)
        self.assertEqual(result.overall_score, 100.0)
        self.assertEqual(result.job_skills, [])
        self.assertTrue(any("null" in warning for warning in result.warnings))
        self.assertTrue(any("yalnızca metin" in warning for warning in result.warnings))
        self.assertFalse(any("%70" in warning for warning in result.warnings))
        self.assertIn("kesinlikle yoktur anlamına gelmez", " ".join(result.recommendations))

    def test_recommendations_are_deterministic(self) -> None:
        first = build_analysis("Python Django", "SAP ABAP Fiori")
        second = build_analysis("Python Django", "SAP ABAP Fiori")
        self.assertEqual(first.recommendations, second.recommendations)
        self.assertEqual(first.model_dump(), second.model_dump())

    def test_response_has_no_raw_text_field(self) -> None:
        with self.assertRaises(ValidationError):
            AnalysisResponse(
                overall_score=0,
                textual_similarity=0,
                skill_match_score=0,
                matched_skills=[],
                missing_skills=[],
                additional_skills=[],
                resume_skills=[],
                job_skills=[],
                recommendations=[],
                warnings=[],
                resume_text=MARKER,  # type: ignore[call-arg]
            )


class PdfTests(unittest.TestCase):
    def test_valid_pdf_text_is_extracted_in_memory(self) -> None:
        before = {path.name for path in ROOT.iterdir()}
        payload = make_pdf("Python developer with Django and PostgreSQL experience.")
        text = extract_pdf_text(payload)
        after = {path.name for path in ROOT.iterdir()}
        self.assertIn("Python", text)
        self.assertIn("PostgreSQL", text)
        self.assertEqual(before, after)

    def test_turkish_pdf_keeps_characters(self) -> None:
        if not FONT_PATH.exists():
            self.skipTest("Arial font is required to embed Turkish text")
        text = "Python ile doğal dil işleme ve makine öğrenmesi"
        extracted = extract_pdf_text(make_pdf(text))
        self.assertEqual(
            extract_skills(extracted),
            ["Python", "Natural Language Processing", "Machine Learning"],
        )
        score, _ = textual_similarity(extracted, text)
        self.assertEqual(score, 100.0)

    def test_invalid_pdfs(self) -> None:
        cases = [
            (b"", MSG_EMPTY_FILE, 400),
            (b"this is not a pdf", MSG_NOT_PDF, 400),
            (b"%PDF-1.7\nthis is not a real pdf body", MSG_CORRUPT, 400),
            (b"x" * (5 * 1024 * 1024 + 1), MSG_TOO_LARGE, 413),
            (make_pdf("", pages=21), MSG_TOO_MANY_PAGES, 400),
            (make_pdf(""), MSG_EMPTY_TEXT, 400),
            (make_pdf("", image=True), MSG_SCANNED, 400),
            (
                make_pdf("Secret Python resume text for encryption check.", encrypt=True),
                MSG_ENCRYPTED,
                400,
            ),
        ]
        for payload, message, status in cases:
            with self.subTest(message=message):
                with self.assertRaises(PdfValidationError) as caught:
                    extract_pdf_text(payload)
                self.assertEqual(caught.exception.message, message)
                self.assertEqual(caught.exception.status_code, status)


class EndpointTests(unittest.TestCase):
    def test_routes_exist(self) -> None:
        paths = {getattr(route, "path", None) for route in app.routes}
        self.assertIn("/", paths)
        self.assertIn("/api/health", paths)
        self.assertIn("/api/analyze", paths)

    def test_cors_origin_list(self) -> None:
        origins = resolve_cors_origins(None)
        self.assertEqual(
            origins,
            ["http://localhost:5173", "http://127.0.0.1:5173"],
        )
        extended = resolve_cors_origins(
            "https://app.example.com/, http://localhost:5173, , https://jobs.example.com"
        )
        self.assertEqual(
            extended,
            [
                "http://localhost:5173",
                "http://127.0.0.1:5173",
                "https://app.example.com",
                "https://jobs.example.com",
            ],
        )

    def test_analyze_hides_resume_text_and_cleans_labels(self) -> None:
        payload = make_pdf(f"Python Django PostgreSQL {MARKER}")
        job_text = "Python Django PostgreSQL"
        result = asyncio.run(
            analyze(
                upload_from(payload),
                f"  {job_text}  ",
                "  Acme  A.Ş. ",
                "  Veri  Bilimci ",
            )
        )
        dumped = json.dumps(result.model_dump(), ensure_ascii=False)
        extracted = extract_pdf_text(payload)
        raw, _ = textual_similarity(extracted, job_text)
        self.assertNotIn(MARKER, dumped)
        self.assertNotIn("resume_text", dumped)
        self.assertIn(MARKER, extracted)
        self.assertEqual(result.skill_match_score, 100.0)
        self.assertEqual(result.textual_similarity, round_score(raw))
        self.assertEqual(result.overall_score, rounded_overall(100.0, raw))
        self.assertLess(result.textual_similarity, 100.0)
        self.assertEqual(result.company, "Acme A.Ş.")
        self.assertEqual(result.position, "Veri Bilimci")
        self.assertIn("Python", result.resume_skills)
        self.assertEqual(
            set(result.model_dump()),
            {
                "overall_score",
                "textual_similarity",
                "skill_match_score",
                "matched_skills",
                "missing_skills",
                "additional_skills",
                "resume_skills",
                "job_skills",
                "recommendations",
                "warnings",
                "company",
                "position",
            },
        )

    def test_analyze_validation_errors(self) -> None:
        valid_pdf = make_pdf("Python developer with Django experience.")
        with self.assertRaises(HTTPException) as empty_job:
            asyncio.run(analyze(upload_from(valid_pdf), "   ", None, None))
        self.assertEqual(empty_job.exception.status_code, 422)
        self.assertIn("boş olamaz", str(empty_job.exception.detail))

        with self.assertRaises(HTTPException) as long_company:
            asyncio.run(analyze(upload_from(valid_pdf), "Python developer", "A" * 121, None))
        self.assertEqual(long_company.exception.status_code, 422)

        with self.assertRaises(HTTPException) as not_pdf:
            asyncio.run(analyze(upload_from(b"not a pdf"), "Python developer", None, None))
        self.assertEqual(not_pdf.exception.status_code, 400)
        self.assertEqual(not_pdf.exception.detail, MSG_NOT_PDF)

        oversized = b"x" * (5 * 1024 * 1024 + 1)
        with self.assertRaises(HTTPException) as too_big:
            asyncio.run(analyze(upload_from(oversized), "Python developer", None, None))
        self.assertEqual(too_big.exception.status_code, 413)
        self.assertEqual(too_big.exception.detail, MSG_TOO_LARGE)


class ApiServerTests(unittest.TestCase):
    port = 0
    server = None
    thread: threading.Thread | None = None

    @classmethod
    def setUpClass(cls) -> None:
        import uvicorn

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            cls.port = sock.getsockname()[1]
        config = uvicorn.Config(
            app,
            host="127.0.0.1",
            port=cls.port,
            log_level="error",
            access_log=False,
        )
        cls.server = uvicorn.Server(config)
        cls.thread = threading.Thread(target=cls.server.run, daemon=True)
        cls.thread.start()
        deadline = time.time() + 8
        last_error: Exception | None = None
        while time.time() < deadline:
            try:
                with urlopen(f"http://127.0.0.1:{cls.port}/api/health", timeout=0.4) as response:
                    if response.status == 200:
                        return
            except (URLError, TimeoutError, ConnectionError) as exc:
                last_error = exc
                time.sleep(0.1)
        raise RuntimeError(f"API did not start: {last_error}")

    @classmethod
    def tearDownClass(cls) -> None:
        if cls.server is not None:
            cls.server.should_exit = True
        if cls.thread is not None:
            cls.thread.join(timeout=5)

    def request(
        self,
        path: str,
        *,
        data: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        request = Request(f"http://127.0.0.1:{self.port}{path}", data=data, headers=headers or {})
        try:
            with urlopen(request, timeout=10) as response:
                return response.status, dict(response.headers), response.read()
        except HTTPError as exc:
            return exc.code, dict(exc.headers), exc.read()

    def test_health_root_and_cors(self) -> None:
        status, headers, body = self.request("/api/health", headers={"Origin": "http://localhost:5173"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["status"], "ok")
        self.assertEqual(headers.get("access-control-allow-origin"), "http://localhost:5173")

        status, headers, body = self.request("/", headers={"Origin": "http://127.0.0.1:5173"})
        payload = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(payload["service"], "CareerMatch AI")
        self.assertEqual(headers.get("access-control-allow-origin"), "http://127.0.0.1:5173")

        status, headers, _ = self.request("/api/health", headers={"Origin": "http://evil.example"})
        self.assertEqual(status, 200)
        self.assertNotEqual(headers.get("access-control-allow-origin"), "http://evil.example")

    def test_http_analyze_and_invalid_pdf(self) -> None:
        pdf = make_pdf(f"Python Django PostgreSQL {MARKER}")
        job_text = "Python Django PostgreSQL"
        body, content_type = encode_multipart(
            {
                "job_description": job_text,
                "company": "Kuzey",
                "position": "Veri Bilimci",
            },
            ("resume", "cv.pdf", pdf, "application/pdf"),
        )
        status, _, raw = self.request(
            "/api/analyze",
            data=body,
            headers={"Content-Type": content_type},
        )
        self.assertEqual(status, 200)
        payload = json.loads(raw)
        similarity, _ = textual_similarity(extract_pdf_text(pdf), job_text)
        self.assertEqual(payload["skill_match_score"], 100.0)
        self.assertEqual(payload["overall_score"], rounded_overall(100.0, similarity))
        self.assertEqual(payload["company"], "Kuzey")
        self.assertEqual(payload["position"], "Veri Bilimci")
        self.assertNotIn(MARKER, raw.decode())

        optional_body, optional_type = encode_multipart(
            {"job_description": job_text},
            ("resume", "cv.pdf", pdf, "application/pdf"),
        )
        status, _, raw = self.request(
            "/api/analyze",
            data=optional_body,
            headers={"Content-Type": optional_type},
        )
        self.assertEqual(status, 200)
        optional_payload = json.loads(raw)
        self.assertIsNone(optional_payload["company"])
        self.assertIsNone(optional_payload["position"])
        self.assertEqual(optional_payload["overall_score"], payload["overall_score"])
        self.assertNotIn("resume_text", payload)

        invalid_body, invalid_type = encode_multipart(
            {"job_description": "Python developer"},
            ("resume", "notes.txt", b"not a pdf", "text/plain"),
        )
        status, _, raw = self.request(
            "/api/analyze",
            data=invalid_body,
            headers={"Content-Type": invalid_type},
        )
        self.assertEqual(status, 400)
        self.assertEqual(json.loads(raw)["detail"], MSG_NOT_PDF)

        status, _, raw = self.request(
            "/api/analyze",
            data=encode_multipart({})[0],
            headers={"Content-Type": encode_multipart({})[1]},
        )
        self.assertEqual(status, 422)
        self.assertIn("job_description", json.loads(raw)["detail"])


if __name__ == "__main__":
    unittest.main()
