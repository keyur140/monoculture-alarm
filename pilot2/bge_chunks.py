"""Resumable BGE embedding of works_pilot_sample.parquet, in fixed row chunks.
Each chunk is saved as soon as it is done, so a restart loses at most one chunk."""
import sys, os, json, time, hashlib, numpy as np, pandas as pd, torch
from sentence_transformers import SentenceTransformer
sample, outdir = sys.argv[1], sys.argv[2]
CH = 2048
os.makedirs(outdir, exist_ok=True)
torch.set_num_threads(os.cpu_count())
d = pd.read_parquet(sample, columns=["work_id", "title", "abstract"])
texts = (d["title"].fillna("") + ". " + d["abstract"].fillna("")).tolist()
m = SentenceTransformer("BAAI/bge-base-en-v1.5", device="cpu")
nchunks = (len(texts) + CH - 1) // CH
for c in range(nchunks):
    f = f"{outdir}/chunk_{c:04d}.npy"
    if os.path.exists(f):
        continue
    t0 = time.time()
    X = m.encode(texts[c*CH:(c+1)*CH], batch_size=32, normalize_embeddings=True, convert_to_numpy=True)
    np.save(f + ".tmp.npy", X.astype(np.float32)); os.replace(f + ".tmp.npy", f)
    print(f"chunk {c+1}/{nchunks} {time.time()-t0:.0f}s", flush=True)
# merge
V = np.vstack([np.load(f"{outdir}/chunk_{c:04d}.npy") for c in range(nchunks)])
assert V.shape == (len(d), 768) and np.isfinite(V).all()
P = os.path.dirname(sample)
np.save(f"{P}/bge_vectors.npy", V)
pd.DataFrame({"work_id": d["work_id"], "text_sha256": [hashlib.sha256(t.encode("utf-8")).hexdigest() for t in texts]}).to_parquet(f"{P}/bge_index.parquet", index=False)
json.dump({"model": "BAAI/bge-base-en-v1.5", "text": "title + '. ' + abstract", "normalize": True,
           "max_seq_length": m.max_seq_length, "n": len(d), "device": "cpu", "torch": torch.__version__,
           "rows_aligned_to": "works_pilot_sample.parquet"}, open(f"{P}/bge_meta.json", "w"), indent=2)
print("MERGED", V.shape, flush=True)
