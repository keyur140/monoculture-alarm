# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""OpenAI-compatible chat client for open-source models (Ollama, vLLM, ...).

Every call is cached on disk by the SHA-256 of its full request, and logged
to a JSONL call log with request hash, response hash, model, params and
timing. Re-running a stage re-uses the cache, so results are reproducible
and the exact generations are part of the audit trail.
"""
from __future__ import annotations
import json
import os
import threading
import time
from pathlib import Path

import requests

from .provenance import data_path, sha256_json, sha256_text

_lock = threading.Lock()


class LLM:
    def __init__(self, name: str, spec: dict, call_log: Path | None = None):
        self.name = name
        self.model = spec["model"]
        self.base_url = os.environ.get(spec["base_url_env"], "").rstrip("/")
        self.api_key = os.environ.get(spec.get("api_key_env", ""), "none")
        self.mock = self.base_url.startswith("mock")
        if not self.base_url:
            raise RuntimeError(f"env var {spec['base_url_env']} not set (see .env.example)")
        self.cache_dir = data_path("llm_cache", "x").parent
        self.call_log = call_log
        self.s = requests.Session()
        self._check_pin()

    def _check_pin(self):
        """Stop if the server now serves a different build of a pinned model."""
        if self.mock:
            return
        from .pin import load, served_digest
        p = load().get("llms", {}).get(self.name)
        if p and p.get("digest"):
            now = served_digest(self.base_url, self.model)
            if now and now != p["digest"]:
                raise RuntimeError(f"{self.name}: served digest {now[:12]} != pinned {p['digest'][:12]} "
                                   f"for {self.model}. Re-pull the pinned model or log a deviation.")

    def chat(self, messages: list[dict], temperature: float = 0.0, max_tokens: int = 800,
             seed: int | None = None, json_mode: bool = False, tag: str = "") -> str:
        req = {"model": self.model, "messages": messages, "temperature": temperature,
               "max_tokens": max_tokens}
        if seed is not None:
            req["seed"] = seed
        if json_mode:
            req["response_format"] = {"type": "json_object"}
        h = sha256_json(req)
        cache = self.cache_dir / f"{h}.json"
        if cache.exists():
            return json.loads(cache.read_text())["content"]
        if self.mock:
            from .mock_llm import respond
            return respond(self.model, messages, seed)
        t0 = time.time()
        last_err = None
        for attempt in range(5):
            try:
                r = self.s.post(f"{self.base_url}/chat/completions", json=req, timeout=600,
                                headers={"Authorization": f"Bearer {self.api_key}"})
                if r.status_code == 200:
                    data = r.json()
                    content = data["choices"][0]["message"]["content"] or ""
                    rec = {"request_sha256": h, "content": content,
                           "response_sha256": sha256_text(content),
                           "usage": data.get("usage"), "model_reported": data.get("model")}
                    cache.write_text(json.dumps(rec))
                    if self.call_log:
                        with _lock, open(self.call_log, "a") as f:
                            f.write(json.dumps({"llm": self.name, "model": self.model, "tag": tag,
                                                "request_sha256": h, "response_sha256": rec["response_sha256"],
                                                "temperature": temperature, "seed": seed,
                                                "latency_s": round(time.time() - t0, 2),
                                                "usage": data.get("usage"),
                                                "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
                    return content
                last_err = f"HTTP {r.status_code}: {r.text[:200]}"
            except requests.RequestException as e:
                last_err = str(e)
            time.sleep(2 ** attempt)
        raise RuntimeError(f"LLM {self.name} failed: {last_err}")


def parse_json(text: str) -> dict | None:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("{"):]
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b < 0:
        return None
    try:
        return json.loads(text[a:b + 1])
    except json.JSONDecodeError:
        return None


def get_llms(cfg: dict, names: list[str], call_log: Path | None = None) -> dict[str, LLM]:
    return {n: LLM(n, cfg["llms"][n], call_log) for n in names}
