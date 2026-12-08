"""Real MiniLM checks. Skipped unless CAREERMATCH_RUN_SEMANTIC_INTEGRATION=1.

Ordinary unit tests must not import or download this model. This module loads
the already cached snapshot with HF_HUB_OFFLINE=1 and uses synthetic text only.
"""

from __future__ import annotations

import io
import os
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))

from fastapi import UploadFile

from main import analyze_job
from services.pdf_reader import extract_pdf_text
from services.recommendation_engine import build_analysis
from services.semantic_analyzer import (
    MODEL_NAME,
    loaded_parameter_device,
    reset_semantic_state,
    runtime_device,
    semantic_similarity,
)
import services.semantic_analyzer as semantic_module
from test_platform import make_pdf

RUN = os.getenv("CAREERMATCH_RUN_SEMANTIC_INTEGRATION") == "1"
CACHE = (
    Path.home()
    / ".cache/huggingface/hub/models--sentence-transformers--paraphrase-multilingual-MiniLM-L12-v2"
    / "snapshots"
)
TR_SAME = "Python ile FastAPI servisleri geliştiriyorum."
EN_SAME = "I develop backend services with Python and FastAPI."
TR_PARAPHRASE = "Python ve FastAPI kullanarak arka uç servisleri yazıyorum."
UNRELATED = "Bugün sahilde yürüdüm ve çay içtim."


def _snapshot_bytes() -> int:
    if not CACHE.is_dir():
        return 0
    seen: set[tuple[int, int]] = set()
    total = 0
    for path in CACHE.rglob("*"):
        if not path.is_file():
            continue
        try:
            stat = path.stat()
        except OSError:
            continue
        key = (stat.st_dev, stat.st_ino)
        if key in seen:
            continue
        seen.add(key)
        total += stat.st_size
    return total


@unittest.skipUnless(RUN, "Set CAREERMATCH_RUN_SEMANTIC_INTEGRATION=1 to load the cached model.")
class RealSemanticIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        os.environ.pop("CAREERMATCH_SEMANTIC", None)
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        reset_semantic_state()
        self._original_load = semantic_module._load_model
        self.loads = 0

        def counted():
            self.loads += 1
            return self._original_load()

        semantic_module._load_model = counted

    def tearDown(self) -> None:
        semantic_module._load_model = self._original_load
        os.environ.pop("HF_HUB_OFFLINE", None)
        os.environ.pop("TRANSFORMERS_OFFLINE", None)
        os.environ.pop("CAREERMATCH_SEMANTIC", None)
        reset_semantic_state()

    def test_cached_model_scores_device_and_endpoint(self) -> None:
        import psutil
        import torch

        self.assertTrue(torch.backends.mps.is_available())
        cache_bytes = _snapshot_bytes()
        self.assertGreater(cache_bytes, 400_000_000, f"cached snapshot is {cache_bytes} bytes")

        process = psutil.Process()
        rss_before = process.memory_info().rss
        started = time.perf_counter()
        turkish_same = semantic_similarity(TR_SAME, TR_SAME)
        load_seconds = time.perf_counter() - started
        rss_after = process.memory_info().rss

        self.assertEqual(self.loads, 1)
        self.assertEqual(turkish_same.method, MODEL_NAME)
        self.assertIsNone(turkish_same.warning)
        self.assertIsNotNone(turkish_same.score)
        self.assertGreaterEqual(turkish_same.score, 95.0)
        self.assertLessEqual(turkish_same.score, 100.0)

        module_device = runtime_device() or ""
        parameter_device = loaded_parameter_device() or ""
        self.assertIn("mps", module_device.lower())
        self.assertIn("mps", parameter_device.lower())

        cached_start = time.perf_counter()
        english_same = semantic_similarity(EN_SAME, EN_SAME)
        cached_seconds = time.perf_counter() - cached_start
        paraphrase = semantic_similarity(TR_SAME, EN_SAME)
        turkish_paraphrase = semantic_similarity(TR_SAME, TR_PARAPHRASE)
        unrelated = semantic_similarity(TR_SAME, UNRELATED)
        self.assertEqual(self.loads, 1)
        self.assertEqual(english_same.method, MODEL_NAME)
        self.assertGreaterEqual(english_same.score, 95.0)
        self.assertGreater(paraphrase.score, unrelated.score)
        self.assertGreater(turkish_paraphrase.score, unrelated.score)
        self.assertGreater(turkish_same.score, unrelated.score)

        marker = "ZZQSYNTHETICRESUME99"
        resume = "\n".join(
            [
                "Deneyim",
                "Python ile FastAPI servisleri geliştirdim.",
                marker,
                "Eğitim",
                "Lisans",
                "Teknik beceriler",
                "SQL",
            ]
        )
        payload = make_pdf(resume)
        job_text = "Python bilgisi zorunludur. FastAPI ile REST servisi geliştirmek gereklidir."
        import asyncio

        upload = UploadFile(filename="sentetik.pdf", file=io.BytesIO(payload))
        endpoint_started = time.perf_counter()
        result = asyncio.run(analyze_job(upload, job_text, "Kuzey", "Geliştirici"))
        endpoint_seconds = time.perf_counter() - endpoint_started
        extracted = extract_pdf_text(payload)
        base = build_analysis(extracted, job_text, "Kuzey", "Geliştirici")
        self.assertEqual(self.loads, 1)
        self.assertEqual(result.similarity_method, MODEL_NAME)
        self.assertIsNone(result.semantic_warning)
        self.assertIsNotNone(result.semantic_similarity)
        self.assertGreaterEqual(result.semantic_similarity, 0.0)
        self.assertLessEqual(result.semantic_similarity, 100.0)
        self.assertEqual(result.analysis.overall_score, base.overall_score)
        self.assertEqual(result.analysis.textual_similarity, base.textual_similarity)
        self.assertEqual(result.analysis.skill_match_score, base.skill_match_score)
        self.assertNotIn(marker, result.model_dump_json())

        os.environ["CAREERMATCH_SEMANTIC"] = "0"
        disabled = semantic_similarity(TR_SAME, TR_SAME)
        self.assertIsNone(disabled.score)
        self.assertEqual(disabled.method, "tf-idf")
        self.assertIn("CAREERMATCH_SEMANTIC=0", disabled.warning or "")
        self.assertEqual(self.loads, 1)

        os.environ["CAREERMATCH_SEMANTIC"] = "auto"
        restored = semantic_similarity(TR_SAME, TR_SAME)
        self.assertEqual(restored.score, turkish_same.score)
        self.assertEqual(restored.method, MODEL_NAME)
        self.assertEqual(self.loads, 1)

        print(
            "SEMANTIC_INTEGRATION "
            f"module_device={module_device} parameter_device={parameter_device} "
            f"load_s={load_seconds:.3f} cached_encode_s={cached_seconds:.3f} "
            f"endpoint_s={endpoint_seconds:.3f} "
            f"rss_before={rss_before} rss_after={rss_after} "
            f"cache_bytes={cache_bytes} loads={self.loads} "
            f"tr_identical={turkish_same.score:.4f} en_identical={english_same.score:.4f} "
            f"tr_en={paraphrase.score:.4f} tr_paraphrase={turkish_paraphrase.score:.4f} "
            f"unrelated={unrelated.score:.4f} "
            f"endpoint_semantic={result.semantic_similarity} "
            f"endpoint_overall={result.analysis.overall_score} "
            f"endpoint_textual={result.analysis.textual_similarity} "
            f"endpoint_skill={result.analysis.skill_match_score}",
            file=sys.stderr,
        )
