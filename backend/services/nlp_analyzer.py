"""Turkish and English text similarity with TF-IDF and cosine similarity."""

from __future__ import annotations

import math
import re
import unicodedata

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

_TURKISH_SPECIFIC = re.compile(r"[çğıöşüÇĞÖŞÜı]")
_INVISIBLE = re.compile(r"[\u200b\u200c\u200d\ufeff]")
_TOKEN = re.compile(r"(?u)\b\w\w+\b")

_TURKISH_STOP_WORDS = frozenset(
    {
        "ve",
        "ile",
        "bir",
        "için",
        "bu",
        "şu",
        "da",
        "de",
        "mi",
        "mı",
        "mu",
        "mü",
        "gibi",
        "olan",
        "olarak",
        "veya",
        "ya",
        "ama",
        "çok",
        "daha",
        "en",
        "her",
        "kadar",
        "göre",
        "üzerinde",
        "içinde",
        "diye",
        "ki",
        "değil",
        "ancak",
        "hem",
        "ise",
        "yani",
        "vb",
        "vs",
        "olanlar",
        "üzere",
        "sonra",
        "önce",
        "az",
        "var",
        "yok",
    }
)

STOP_WORDS = frozenset(ENGLISH_STOP_WORDS).union(_TURKISH_STOP_WORDS)

MSG_INVALID_INPUT = (
    "Metin benzerliği için geçersiz girdi alındı. Benzerlik 0 olarak kabul edildi."
)
MSG_EMPTY_TEXT = (
    "Karşılaştırılacak metinlerde yeterli sözcük bulunamadı. "
    "Metin benzerliği 0 olarak kabul edildi."
)
MSG_ONE_SIDED = (
    "Metinlerden biri ön işlemeden sonra boş kaldı. "
    "Metin benzerliği 0 olarak kabul edildi."
)
MSG_EMPTY_VOCAB = (
    "Metinler ortak bir sözcük dağarcığı oluşturmadığı için "
    "metin benzerliği 0 olarak kabul edildi."
)


def lowercase_bilingual(text: str) -> str:
    """Normalize Unicode and lowercase Turkish and English text consistently.

    The dotted capital I (İ) is always mapped to i. A dotless conversion of
    ASCII I is applied only inside a word that already contains a Turkish
    specific letter, so English words such as MACHINE stay readable.
    """
    if not isinstance(text, str):
        return ""

    normalized = unicodedata.normalize("NFKC", text)
    normalized = normalized.replace("\u00ad", "")
    normalized = _INVISIBLE.sub("", normalized)
    normalized = normalized.replace("İ", "i")

    def convert(match: re.Match[str]) -> str:
        word = match.group(0)
        if _TURKISH_SPECIFIC.search(word):
            return word.replace("I", "ı").lower()
        return word.lower()

    return re.sub(r"\w+", convert, normalized, flags=re.UNICODE)


def preprocess_text(text: str) -> str:
    """Prepare free text for TF-IDF without removing Turkish letters."""
    lowered = lowercase_bilingual(text)
    lowered = re.sub(r"\bc\s*\+\+", "cplusplus", lowered)
    lowered = re.sub(r"\bc\s*#", "csharp", lowered)
    lowered = re.sub(r"\bnode\s*\.\s*js\b", "nodejs", lowered)
    lowered = re.sub(r"https?://\S+|www\.\S+", " ", lowered)
    lowered = re.sub(r"\S+@\S+", " ", lowered)
    letters = re.sub(r"[^\w\s]", " ", lowered, flags=re.UNICODE)
    return re.sub(r"\s+", " ", letters).strip()


def _content_tokens(text: str) -> list[str]:
    return [token for token in _TOKEN.findall(text) if token not in STOP_WORDS]


def textual_similarity(left: str, right: str) -> tuple[float, list[str]]:
    """Return cosine similarity of two texts on a 0-100 scale.

    The value is not rounded. Callers round it together with the other scores.
    Invalid or empty input yields 0 and a Turkish warning instead of raising.
    """
    if not isinstance(left, str) or not isinstance(right, str):
        return 0.0, [MSG_INVALID_INPUT]

    processed = [preprocess_text(left), preprocess_text(right)]
    token_sets = [_content_tokens(text) for text in processed]
    if not token_sets[0] and not token_sets[1]:
        return 0.0, [MSG_EMPTY_TEXT]
    if not token_sets[0] or not token_sets[1]:
        return 0.0, [MSG_ONE_SIDED]

    try:
        vectorizer = TfidfVectorizer(
            lowercase=False,
            preprocessor=None,
            stop_words=sorted(STOP_WORDS),
            token_pattern=r"(?u)\b\w\w+\b",
            ngram_range=(1, 2),
            norm="l2",
            use_idf=True,
            smooth_idf=True,
            sublinear_tf=False,
        )
        matrix = vectorizer.fit_transform(processed)
        similarity = float(cosine_similarity(matrix[0], matrix[1])[0, 0])
    except ValueError:
        return 0.0, [MSG_EMPTY_VOCAB]

    if not math.isfinite(similarity):
        similarity = 0.0
    similarity = min(1.0, max(0.0, similarity))
    return similarity * 100.0, []
