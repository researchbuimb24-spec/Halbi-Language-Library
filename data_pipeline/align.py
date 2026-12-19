"""Cross-lingual sentence alignment using LaBSE (Apache 2.0)."""

from __future__ import annotations

from collections.abc import Sequence


def align_sentences_labse(
    source_sentences: Sequence[str],
    target_sentences: Sequence[str],
    *,
    model_name: str = "sentence-transformers/LaBSE",
    min_similarity: float = 0.65,
) -> list[tuple[str, str, float]]:
    """Align parallel sentence lists using LaBSE cosine similarity.

    Requires optional ``[ml]`` dependency ``sentence-transformers``.
    """
    try:
        import numpy as np
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise ImportError(
            "Install `halbi-translate[ml]` (sentence-transformers) to run LaBSE alignment."
        ) from exc

    if not source_sentences or not target_sentences:
        return []

    model = SentenceTransformer(model_name)
    src_emb = model.encode(list(source_sentences), normalize_embeddings=True)
    tgt_emb = model.encode(list(target_sentences), normalize_embeddings=True)
    sim_matrix = np.matmul(src_emb, tgt_emb.T)

    aligned: list[tuple[str, str, float]] = []
    for i, src_sent in enumerate(source_sentences):
        best_j = int(np.argmax(sim_matrix[i]))
        score = float(sim_matrix[i, best_j])
        if score >= min_similarity:
            aligned.append((src_sent, target_sentences[best_j], round(score, 4)))
    return aligned
