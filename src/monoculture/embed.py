# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Stage 1b: text embeddings with an open-source model (cached by SHA-256)."""
from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd

from .provenance import Run, data_path, sha256_text


def texts_of(df: pd.DataFrame, mode: str) -> list[str]:
    if mode == "abstract":
        return df["abstract"].fillna("").tolist()
    return (df["title"].fillna("") + ". " + df["abstract"].fillna("")).tolist()


def embed_texts(texts: list[str], ecfg: dict, log=None) -> np.ndarray:
    backend = ecfg["backend"]
    if backend == "sentence_transformers":
        from sentence_transformers import SentenceTransformer
        import torch
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        if log:
            log.info("embedding %d texts with %s on %s", len(texts), ecfg["model"], dev)
        from .pin import load as load_pins
        pin = load_pins().get("embedding", {})
        rev = ecfg.get("revision") or (pin.get("revision") if pin.get("model") == ecfg["model"] else None)
        if log:
            log.info("embedding model %s at revision %s", ecfg["model"], rev or "UNPINNED (run `make pin`)")
        m = SentenceTransformer(ecfg["model"], device=dev, revision=rev)
        X = m.encode(texts, batch_size=ecfg["batch_size"], show_progress_bar=True,
                     normalize_embeddings=ecfg.get("normalize", True), convert_to_numpy=True)
        return X.astype(np.float32)
    if backend == "tfidf":
        # Offline fallback: TF-IDF + truncated SVD (LSA). Deterministic.
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.decomposition import TruncatedSVD
        from sklearn.preprocessing import normalize
        V = TfidfVectorizer(min_df=2, max_df=0.5, stop_words="english", sublinear_tf=True)
        T = V.fit_transform(texts)
        k = max(2, min(256, T.shape[1] - 1, T.shape[0] - 1))
        X = TruncatedSVD(k, random_state=0).fit_transform(T)
        return normalize(X).astype(np.float32)
    raise ValueError(backend)


def run(cfg: dict):
    ecfg = cfg["embedding"]
    with Run("embed", cfg) as R:
        src = data_path("works.parquet")
        R.add_input(src)
        df = pd.read_parquet(src)
        texts = texts_of(df, ecfg["text"])
        shas = [sha256_text(t) for t in texts]
        X = None
        cache = ecfg.get("precomputed")  # {vectors: .npy, index: .parquet with work_id, text_sha256}
        if cache:
            if ecfg["backend"] != "sentence_transformers":
                raise ValueError("embedding.precomputed needs a per-text model (sentence_transformers); "
                                 "TF-IDF vectors depend on the whole corpus and cannot be mixed")
            # Reuse vectors computed earlier with the SAME model and text format.
            # A vector is used only if work_id and the SHA-256 of its exact text match.
            V = np.load(cache["vectors"])
            I = pd.read_parquet(cache["index"])
            R.add_input(Path(cache["vectors"])); R.add_input(Path(cache["index"]))
            pos = {(w, h): i for i, (w, h) in enumerate(zip(I["work_id"], I["text_sha256"]))}
            hit = [pos.get((w, h)) for w, h in zip(df["work_id"], shas)]
            miss = [i for i, h in enumerate(hit) if h is None]
            X = np.zeros((len(df), V.shape[1]), dtype=np.float32)
            ok = [i for i, h in enumerate(hit) if h is not None]
            X[ok] = V[[hit[i] for i in ok]]
            if miss:
                X[miss] = embed_texts([texts[i] for i in miss], ecfg, R.log)
            R.notes.update({"precomputed_hits": len(ok), "computed_now": len(miss)})
            R.log.info("embeddings: %d reused from cache, %d computed now", len(ok), len(miss))
        if X is None:
            X = embed_texts(texts, ecfg, R.log)
        out = data_path("embeddings.npy")
        np.save(out, X)
        pd.DataFrame({"work_id": df["work_id"],
                      "text_sha256": shas}).to_parquet(
            data_path("embeddings_index.parquet"), index=False)
        R.add_output(out)
        R.add_output(data_path("embeddings_index.parquet"))
        if ecfg.get("destyle", False):
            # Same texts with every LLM-style marker word removed, so a change in
            # wording style alone cannot show up as a change in diversity.
            import re
            mk = sorted(set(cfg["field_data"]["llm_dose"]["marker_words"]), key=len, reverse=True)
            pat = re.compile(r"\b(" + "|".join(map(re.escape, mk)) + r")\b", re.I)
            dt = [re.sub(r"\s+", " ", pat.sub(" ", t)).strip() for t in texts]
            Xd = embed_texts(dt, {**ecfg, "precomputed": None}, R.log)
            np.save(data_path("embeddings_destyled.npy"), Xd)
            R.add_output(data_path("embeddings_destyled.npy"))
            R.notes["destyled_texts_changed"] = int(sum(a != b for a, b in zip(texts, dt)))
        R.notes.update({"model": ecfg["model"], "backend": ecfg["backend"], "shape": list(X.shape)})
