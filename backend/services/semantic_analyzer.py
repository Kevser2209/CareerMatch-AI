"""Optional local semantic similarity.

The model is ``paraphrase-multilingual-MiniLM-L12-v2`` from the
sentence-transformers package. It is loaded lazily on the first semantic
request and is never downloaded during import or application startup.

Resource notes:
- Weights download only when semantic analysis is requested and the package
  is installed. They are not fetched during import or application startup.
- The local Hugging Face snapshot measured for revision
  ``e8f8c211226b894fcb81acc59f3b34ba3efd5f42`` is 479,729,010 bytes of unique
  files. ``model.safetensors`` is 470,641,600 bytes. The cache directory is
  ``~/.cache/huggingface/hub/models--sentence-transformers--paraphrase-multilingual-MiniLM-L12-v2``.
- A loaded model stays in this process. Later calls reuse that object and do
  not download again. ``HF_HUB_OFFLINE=1`` can encode from this snapshot.
- Apple Silicon requests the MPS device when ``torch.backends.mps.is_available()``
  is true. ``runtime_device()`` and ``loaded_parameter_device()`` report the
  device stored on the loaded module and on its first parameter.
- The model context is short (about 128 word pieces). Longer texts are split
  into chunks, embedded locally, and averaged. This is an approximation.
- Resume text is not sent to an external inference API. Encoding runs locally
  after the weights are present.
- If the package, weights, or device are unavailable, the score is null.
  The caller keeps the existing TF-IDF score. A semantic score is never invented.

Set ``CAREERMATCH_SEMANTIC=0`` to disable loading without uninstalling the package.
"""

from __future__ import annotations

import math
import os
import re
import threading
from dataclasses import dataclass

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"
MAX_CHUNKS = 16
CHUNK_CHARS = 450

MSG_UNAVAILABLE = (
    "Anlamsal benzerlik hesaplanamadı. sentence-transformers modeli kullanılamıyor. "
    "Genel skor mevcut TF-IDF metin benzerliğiyle hesaplandı. Anlamsal skor üretilmedi."
)
MSG_DISABLED = (
    "Anlamsal benzerlik CAREERMATCH_SEMANTIC=0 ile kapatıldı. "
    "Anlamsal skor üretilmedi. Genel skor TF-IDF formülüyle hesaplandı."
)
MSG_EMPTY = "Anlamsal benzerlik için her iki metinde de yeterli içerik yok."
MSG_FAILED = (
    "Anlamsal model çalıştırılamadı. Anlamsal skor üretilmedi. "
    "Genel skor TF-IDF sonucuna dayanır."
)

_SENTENCE = re.compile(r"[^.!?\n]+(?:[.!?]+|$)")
_model: object | None = None
_error: str | None = None
_runtime_device: str | None = None
_lock = threading.Lock()


@dataclass(frozen=True)
class SemanticAssessment:
    """A measured semantic score, or an explicit statement that none exists."""

    score: float | None
    method: str
    warning: str | None


def reset_semantic_state() -> None:
    """Drop a cached model or failure. Used by tests and process reuse."""
    global _model, _error, _runtime_device
    with _lock:
        _model = None
        _error = None
        _runtime_device = None


def semantic_disabled() -> bool:
    """Return whether the process flag turns semantic loading off."""
    return os.getenv("CAREERMATCH_SEMANTIC", "auto") == "0"


def runtime_device() -> str | None:
    """Return the device recorded on the loaded model, if a load succeeded."""
    return _runtime_device


def loaded_parameter_device() -> str | None:
    """Return the device of the first loaded parameter.

    This is the device PyTorch placed the weights on, which can differ from
    a backend that is merely installed.
    """
    model = _model
    named = getattr(model, "named_parameters", None)
    if not callable(named):
        return None
    for _name, parameter in named():
        device = getattr(parameter, "device", None)
        if device is not None:
            return str(device)
    return None


def _device() -> str:
    try:
        import torch
    except Exception:
        return "cpu"
    mps = getattr(getattr(torch, "backends", None), "mps", None)
    try:
        if mps is not None and mps.is_available():
            return "mps"
    except Exception:
        return "cpu"
    return "cpu"


def _load_model() -> object:
    global _runtime_device
    from sentence_transformers import SentenceTransformer

    requested = _device()
    model = SentenceTransformer(MODEL_NAME, device=requested)
    actual = getattr(model, "device", None)
    _runtime_device = str(actual) if actual is not None else requested
    return model


def _get_model() -> object | None:
    global _model, _error
    if semantic_disabled():
        return None
    if _model is not None:
        return _model
    if _error is not None:
        return None
    with _lock:
        if _model is not None or _error is not None:
            return _model
        try:
            _model = _load_model()
        except Exception as exc:
            _error = exc.__class__.__name__
            return None
    return _model


def chunk_text(text: str, size: int = CHUNK_CHARS) -> list[str]:
    """Split long text into short chunks without cutting every word apart."""
    if not isinstance(text, str):
        return []
    compact = re.sub(r"\s+", " ", text).strip()
    if not compact:
        return []
    sentences = [part.strip() for part in _SENTENCE.findall(compact) if part.strip()]
    if not sentences:
        sentences = [compact]
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        if len(sentence) > size:
            if current:
                chunks.append(current)
                current = ""
            for start in range(0, len(sentence), size):
                chunks.append(sentence[start : start + size])
            continue
        if current and len(current) + 1 + len(sentence) > size:
            chunks.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
        if len(chunks) >= MAX_CHUNKS:
            break
    if current and len(chunks) < MAX_CHUNKS:
        chunks.append(current)
    return chunks[:MAX_CHUNKS]


def _mean(vectors: list[list[float]]) -> list[float] | None:
    if not vectors:
        return None
    width = len(vectors[0])
    if width == 0 or any(len(vector) != width for vector in vectors):
        return None
    totals = [0.0] * width
    for vector in vectors:
        for index, value in enumerate(vector):
            if not math.isfinite(value):
                return None
            totals[index] += value
    return [value / len(vectors) for value in totals]


def _cosine(left: list[float], right: list[float]) -> float | None:
    if len(left) != len(right) or not left:
        return None
    dot = 0.0
    left_norm = 0.0
    right_norm = 0.0
    for left_value, right_value in zip(left, right):
        if not math.isfinite(left_value) or not math.isfinite(right_value):
            return None
        dot += left_value * right_value
        left_norm += left_value * left_value
        right_norm += right_value * right_value
    if left_norm <= 0 or right_norm <= 0:
        return None
    score = dot / (math.sqrt(left_norm) * math.sqrt(right_norm))
    if not math.isfinite(score):
        return None
    return max(-1.0, min(1.0, score))


def _encode(model: object, chunks: list[str]) -> list[list[float]] | None:
    try:
        encoded = model.encode(chunks, show_progress_bar=False)  # type: ignore[attr-defined]
    except Exception:
        return None
    rows: list[list[float]] = []
    for row in encoded:
        values = [float(value) for value in list(row)]
        if not values or any(not math.isfinite(value) for value in values):
            return None
        rows.append(values)
    return rows


def semantic_similarity(left: str, right: str) -> SemanticAssessment:
    """Return a local semantic score, or null when the model cannot run.

    The numeric score is cosine similarity of mean chunk embeddings on a
    0-100 scale. It is not rounded and it is not a hiring probability.
    """
    left_chunks = chunk_text(left)
    right_chunks = chunk_text(right)
    if not left_chunks or not right_chunks:
        return SemanticAssessment(score=None, method="tf-idf", warning=MSG_EMPTY)
    if semantic_disabled():
        return SemanticAssessment(score=None, method="tf-idf", warning=MSG_DISABLED)

    model = _get_model()
    if model is None:
        return SemanticAssessment(score=None, method="tf-idf", warning=MSG_UNAVAILABLE)

    left_vectors = _encode(model, left_chunks)
    right_vectors = _encode(model, right_chunks)
    if left_vectors is None or right_vectors is None:
        return SemanticAssessment(score=None, method="tf-idf", warning=MSG_FAILED)
    left_mean = _mean(left_vectors)
    right_mean = _mean(right_vectors)
    if left_mean is None or right_mean is None:
        return SemanticAssessment(score=None, method="tf-idf", warning=MSG_FAILED)
    cosine = _cosine(left_mean, right_mean)
    if cosine is None:
        return SemanticAssessment(score=None, method="tf-idf", warning=MSG_FAILED)
    scaled = (cosine + 1.0) / 2.0 * 100.0
    return SemanticAssessment(score=scaled, method=MODEL_NAME, warning=None)
