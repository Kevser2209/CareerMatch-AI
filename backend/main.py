"""CareerMatch AI HTTP API.

Resumes are read into memory, analyzed, and discarded. Raw resume text is not
logged and is not part of the response.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.requests import Request

from schemas import (
    AnalysisResponse,
    ComparisonResponse,
    HealthResponse,
    InterviewRequest,
    InterviewResponse,
    JobMatchResponse,
    ResumeAnalysisResponse,
    RootResponse,
)
from services.comparison_engine import compare_jobs
from services.interview_engine import generate_questions
from services.job_analyzer import analyze_job_match
from services.pdf_reader import (
    MAX_PDF_BYTES,
    MSG_TOO_LARGE,
    PdfValidationError,
    extract_pdf_text,
    read_pdf,
)
from services.recommendation_engine import build_analysis
from services.report_engine import (
    ReportFontError,
    render_comparison_csv,
    render_comparison_pdf,
    render_match_pdf,
    render_resume_pdf,
)
from services.resume_analyzer import analyze_resume_text

load_dotenv(Path(__file__).resolve().parent / ".env", override=False)

logger = logging.getLogger("careermatch")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
logger.propagate = False

MAX_JOB_CHARS = 50_000
MAX_LABEL_CHARS = 120


def resolve_cors_origins(extra: str | None = None) -> list[str]:
    """Return local Vite origins plus optional production origins.

    ``extra`` is a comma-separated list, usually from ``CAREERMATCH_CORS_ORIGINS``.
    """
    origins = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    if not extra:
        return origins
    for item in extra.split(","):
        origin = item.strip().rstrip("/")
        if origin and origin not in origins:
            origins.append(origin)
    return origins


app = FastAPI(
    title="CareerMatch AI",
    description=(
        "Özgeçmiş PDF'i ile iş ilanını sezgisel olarak karşılaştırır. "
        "Skorlar işe alım olasılığı veya yetkinlik kanıtı değildir."
    ),
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=resolve_cors_origins(os.getenv("CAREERMATCH_CORS_ORIGINS")),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Return a Turkish validation error without echoing uploaded content."""
    del exc
    logger.info("Request validation failed")
    if request.url.path == "/api/analyze":
        detail = "İstek doğrulanamadı. Zorunlu alanlar: resume (PDF) ve job_description."
    else:
        detail = "İstek doğrulanamadı."
    return JSONResponse(status_code=422, content={"detail": detail})


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    """Hide internal failures without turning deliberate HTTP errors into 500s."""
    del request
    if isinstance(exc, StarletteHTTPException):
        detail = exc.detail if isinstance(exc.detail, str) else "İstek tamamlanamadı."
        return JSONResponse(status_code=exc.status_code, content={"detail": detail})
    logger.error("Unhandled error: %s", exc.__class__.__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "Analiz sırasında beklenmeyen bir hata oluştu."},
    )


def _clean_job_description(value: str) -> str:
    if not isinstance(value, str):
        raise HTTPException(status_code=422, detail="İş ilanı metni geçersiz.")
    cleaned = value.replace("\x00", " ").strip()
    if not cleaned:
        raise HTTPException(status_code=422, detail="İş ilanı metni boş olamaz.")
    if len(cleaned) > MAX_JOB_CHARS:
        raise HTTPException(
            status_code=422,
            detail=f"İş ilanı metni en fazla {MAX_JOB_CHARS} karakter olabilir.",
        )
    return cleaned


def _clean_label(value: str | None, label: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise HTTPException(status_code=422, detail=f"{label} metin olmalıdır.")
    cleaned = " ".join(value.replace("\x00", " ").split())
    if not cleaned:
        return None
    if len(cleaned) > MAX_LABEL_CHARS:
        raise HTTPException(
            status_code=422,
            detail=f"{label} en fazla {MAX_LABEL_CHARS} karakter olabilir.",
        )
    return cleaned


async def _read_upload(upload: UploadFile) -> bytes:
    """Read an upload into memory and stop once it exceeds the PDF limit."""
    chunks: list[bytes] = []
    total = 0
    try:
        while True:
            chunk = await upload.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_PDF_BYTES:
                raise HTTPException(status_code=413, detail=MSG_TOO_LARGE)
            chunks.append(chunk)
    finally:
        await upload.close()
    return b"".join(chunks)


def _analyze_payload(
    payload: bytes,
    job_text: str,
    company: str | None,
    position: str | None,
) -> AnalysisResponse:
    resume_text = extract_pdf_text(payload)
    return build_analysis(resume_text, job_text, company, position)


@app.get("/", response_model=RootResponse)
def read_root() -> RootResponse:
    """Describe the service without accepting resume data."""
    return RootResponse(
        service="CareerMatch AI",
        message="Özgeçmiş ve iş ilanı eşleştirme API'si hazır.",
        health="/api/health",
        analyze="/api/analyze",
    )


@app.get("/api/health", response_model=HealthResponse)
def read_health() -> HealthResponse:
    """Report that the API process is responding."""
    return HealthResponse(status="ok", service="careermatch-ai")


@app.post("/api/analyze", response_model=AnalysisResponse)
async def analyze(
    resume: UploadFile = File(description="PDF özgeçmiş"),
    job_description: str = Form(description="İş ilanı metni"),
    company: str | None = Form(default=None, description="Şirket adı"),
    position: str | None = Form(default=None, description="Pozisyon"),
) -> AnalysisResponse:
    """Compare one PDF resume with one job description.

    The file is processed in memory and is not stored. The response contains
    scores, catalog skill names, recommendations, and warnings.
    """
    payload = await _read_upload(resume)
    job_text = _clean_job_description(job_description)
    company_name = _clean_label(company, "Şirket adı")
    position_name = _clean_label(position, "Pozisyon")
    try:
        return await run_in_threadpool(
            _analyze_payload,
            payload,
            job_text,
            company_name,
            position_name,
        )
    except PdfValidationError as exc:
        logger.info("PDF rejected with status %s", exc.status_code)
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Unhandled analysis error: %s", exc.__class__.__name__)
        raise HTTPException(
            status_code=500,
            detail="Analiz sırasında beklenmeyen bir hata oluştu.",
        ) from None


def _pdf_response(payload: bytes, filename: str) -> Response:
    return Response(
        content=payload,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _parse_jobs(raw: str) -> list[dict[str, str | None]]:
    if len(raw) > 300_000:
        raise HTTPException(status_code=422, detail="İş ilanı listesi çok uzun.")
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=422, detail="İş ilanı listesi geçerli bir JSON olmalıdır.") from exc
    if not isinstance(payload, list):
        raise HTTPException(status_code=422, detail="İş ilanı listesi bir dizi olmalıdır.")
    if not 2 <= len(payload) <= 5:
        raise HTTPException(
            status_code=422,
            detail="Karşılaştırma için 2 ile 5 arasında iş ilanı gönderin.",
        )
    jobs: list[dict[str, str | None]] = []
    for item in payload:
        if not isinstance(item, dict):
            raise HTTPException(status_code=422, detail="Her iş ilanı bir nesne olmalıdır.")
        description_value = item.get("job_description")
        if not isinstance(description_value, str):
            raise HTTPException(status_code=422, detail="İş ilanı metni geçersiz.")
        description = _clean_job_description(description_value)
        jobs.append(
            {
                "job_description": description,
                "company": _clean_label(
                    item.get("company") if isinstance(item.get("company"), str) else None,
                    "Şirket adı",
                ),
                "position": _clean_label(
                    item.get("position") if isinstance(item.get("position"), str) else None,
                    "Pozisyon",
                ),
            }
        )
    return jobs


def _checked_interview(request: InterviewRequest) -> InterviewResponse:
    for skill in request.skills:
        if not isinstance(skill, str) or not skill.strip() or len(skill) > 80:
            raise HTTPException(status_code=422, detail="Beceri adları 1 ile 80 karakter arasında olmalıdır.")
    result = generate_questions(
        position=_clean_label(request.position, "Pozisyon"),
        skills=[skill.strip() for skill in request.skills],
        difficulty=request.difficulty,
        limit=request.limit,
    )
    return InterviewResponse.model_validate(result)


@app.post("/api/resume/analyze", response_model=ResumeAnalysisResponse)
async def analyze_resume(resume: UploadFile = File(description="PDF özgeçmiş")) -> ResumeAnalysisResponse:
    """Describe resume structure without returning the resume text."""
    payload = await _read_upload(resume)
    try:
        document = await run_in_threadpool(read_pdf, payload)
        profile = await run_in_threadpool(analyze_resume_text, document.text, document.page_count)
        return ResumeAnalysisResponse.model_validate(profile)
    except PdfValidationError as exc:
        logger.info("PDF rejected with status %s", exc.status_code)
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Unhandled resume analysis error: %s", exc.__class__.__name__)
        raise HTTPException(
            status_code=500,
            detail="Analiz sırasında beklenmeyen bir hata oluştu.",
        ) from None


@app.post("/api/jobs/analyze", response_model=JobMatchResponse)
async def analyze_job(
    resume: UploadFile = File(description="PDF özgeçmiş"),
    job_description: str = Form(description="İş ilanı metni"),
    company: str | None = Form(default=None),
    position: str | None = Form(default=None),
) -> JobMatchResponse:
    """Extend overlap scoring with explicit requirements and optional semantics."""
    payload = await _read_upload(resume)
    job_text = _clean_job_description(job_description)
    company_name = _clean_label(company, "Şirket adı")
    position_name = _clean_label(position, "Pozisyon")
    try:
        resume_text = await run_in_threadpool(extract_pdf_text, payload)
        match = await run_in_threadpool(
            analyze_job_match,
            resume_text,
            job_text,
            company_name,
            position_name,
        )
        return JobMatchResponse.model_validate(match)
    except PdfValidationError as exc:
        logger.info("PDF rejected with status %s", exc.status_code)
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Unhandled job analysis error: %s", exc.__class__.__name__)
        raise HTTPException(
            status_code=500,
            detail="Analiz sırasında beklenmeyen bir hata oluştu.",
        ) from None


@app.post("/api/jobs/compare", response_model=ComparisonResponse)
async def compare_job_postings(
    resume: UploadFile = File(description="PDF özgeçmiş"),
    jobs: str = Form(description="2 ile 5 iş ilanını içeren JSON dizi"),
) -> ComparisonResponse:
    """Rank several job descriptions against one in-memory resume."""
    payload = await _read_upload(resume)
    parsed = _parse_jobs(jobs)
    try:
        resume_text = await run_in_threadpool(extract_pdf_text, payload)
        comparison = await run_in_threadpool(compare_jobs, resume_text, parsed)
        return ComparisonResponse.model_validate(comparison)
    except PdfValidationError as exc:
        logger.info("PDF rejected with status %s", exc.status_code)
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Unhandled comparison error: %s", exc.__class__.__name__)
        raise HTTPException(
            status_code=500,
            detail="Analiz sırasında beklenmeyen bir hata oluştu.",
        ) from None


@app.post("/api/interview/questions", response_model=InterviewResponse)
def interview_questions(request: InterviewRequest) -> InterviewResponse:
    """Select curated interview questions. Generation is template-based."""
    return _checked_interview(request)


@app.post("/api/reports/resume")
async def resume_report(resume: UploadFile = File(description="PDF özgeçmiş")) -> Response:
    """Return a Turkish PDF report generated only in memory."""
    payload = await _read_upload(resume)
    try:
        document = await run_in_threadpool(read_pdf, payload)
        profile = await run_in_threadpool(analyze_resume_text, document.text, document.page_count)
        pdf = await run_in_threadpool(render_resume_pdf, profile)
        return _pdf_response(pdf, "ozgecmis-analizi.pdf")
    except (PdfValidationError, ReportFontError) as exc:
        status = exc.status_code if isinstance(exc, PdfValidationError) else 500
        logger.info("Report rejected: %s", exc.__class__.__name__)
        raise HTTPException(status_code=status, detail=exc.message) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Unhandled report error: %s", exc.__class__.__name__)
        raise HTTPException(
            status_code=500,
            detail="Analiz sırasında beklenmeyen bir hata oluştu.",
        ) from None


@app.post("/api/reports/match")
async def match_report(
    resume: UploadFile = File(description="PDF özgeçmiş"),
    job_description: str = Form(description="İş ilanı metni"),
    company: str | None = Form(default=None),
    position: str | None = Form(default=None),
) -> Response:
    """Return an in-memory PDF for one job match."""
    payload = await _read_upload(resume)
    job_text = _clean_job_description(job_description)
    try:
        resume_text = await run_in_threadpool(extract_pdf_text, payload)
        match = await run_in_threadpool(
            analyze_job_match,
            resume_text,
            job_text,
            _clean_label(company, "Şirket adı"),
            _clean_label(position, "Pozisyon"),
        )
        pdf = await run_in_threadpool(render_match_pdf, match)
        return _pdf_response(pdf, "is-eslestirme.pdf")
    except (PdfValidationError, ReportFontError) as exc:
        status = exc.status_code if isinstance(exc, PdfValidationError) else 500
        raise HTTPException(status_code=status, detail=exc.message) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Unhandled match report error: %s", exc.__class__.__name__)
        raise HTTPException(
            status_code=500,
            detail="Analiz sırasında beklenmeyen bir hata oluştu.",
        ) from None


@app.post("/api/reports/comparison")
async def comparison_report(
    resume: UploadFile = File(description="PDF özgeçmiş"),
    jobs: str = Form(description="2 ile 5 iş ilanını içeren JSON dizi"),
) -> Response:
    """Return an in-memory PDF for a job comparison."""
    payload = await _read_upload(resume)
    parsed = _parse_jobs(jobs)
    try:
        resume_text = await run_in_threadpool(extract_pdf_text, payload)
        comparison = await run_in_threadpool(compare_jobs, resume_text, parsed)
        pdf = await run_in_threadpool(render_comparison_pdf, comparison)
        return _pdf_response(pdf, "ilan-karsilastirma.pdf")
    except (PdfValidationError, ReportFontError) as exc:
        status = exc.status_code if isinstance(exc, PdfValidationError) else 500
        raise HTTPException(status_code=status, detail=exc.message) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Unhandled comparison report error: %s", exc.__class__.__name__)
        raise HTTPException(
            status_code=500,
            detail="Analiz sırasında beklenmeyen bir hata oluştu.",
        ) from None


@app.post("/api/reports/comparison.csv")
async def comparison_csv(
    resume: UploadFile = File(description="PDF özgeçmiş"),
    jobs: str = Form(description="2 ile 5 iş ilanını içeren JSON dizi"),
) -> Response:
    """Return a CSV comparison with spreadsheet formula injection disabled."""
    payload = await _read_upload(resume)
    parsed = _parse_jobs(jobs)
    try:
        resume_text = await run_in_threadpool(extract_pdf_text, payload)
        comparison = await run_in_threadpool(compare_jobs, resume_text, parsed)
        csv_payload = await run_in_threadpool(render_comparison_csv, comparison)
        return Response(
            content=csv_payload,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="ilan-karsilastirma.csv"'},
        )
    except PdfValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Unhandled CSV error: %s", exc.__class__.__name__)
        raise HTTPException(
            status_code=500,
            detail="Analiz sırasında beklenmeyen bir hata oluştu.",
        ) from None


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
