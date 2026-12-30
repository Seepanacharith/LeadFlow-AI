"""Bound local generation to evidence. Only the workflow can act."""

import hashlib
import json
import re
import threading
import time
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError

ROOT = Path(__file__).resolve().parents[1]
MODEL = "Qwen2.5-0.5B-Instruct-Q4_K_M"
SERVICES = {
    "website": r"\b(web ?site|websit|webiste|landing page|web portal|online store|e-?commerce site|वेबसाइट)\b",
    "chatbot": r"\b(chat ?bot|whatsapp bot|chatbt|customer support bot)\b",
    "mobile app": r"\b(mobile app|android app|ios app|app development)\b",
    "CRM": r"\bcrm\b",
    "SEO": r"\bseo\b",
    "automation": r"\b(automation|automate|workflow)\b",
}
CITIES = [
    "Vizag",
    "Tuni",
    "Hyderabad",
    "Chennai",
    "Mumbai",
    "Pune",
    "Bengaluru",
    "Delhi",
    "Kakinada",
]
MAIL = re.compile(r"[\w.+-]+@[\w.-]+\.\w+", re.I)
PHONE = re.compile(r"(?<!\d)(?:\+?91[ -]?)?[6-9](?:[ -]?\d){9}(?!\d)")


def mask(text):
    text = PHONE.sub("[phone]", MAIL.sub("[email]", text))
    text = re.sub(
        r"(?i)(?:\bmy name is |(?<!\w)@)[\w.-]+(?: [A-Z][a-z]+)?", "[person]", text
    )
    return text


def clean(text):
    text = unicodedata.normalize("NFKC", text)
    return " ".join("".join(c for c in text if unicodedata.category(c) != "Cf").split())


class Facts(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    need: Literal["website", "chatbot", "mobile app", "CRM", "SEO", "automation"] | None
    buying: bool
    inr: int | None
    days: int | None
    decision_maker: bool | None
    company: str | None
    location: str | None


def evidence(text):
    """Restrict generated facts to source spans and explicit unit conversions."""
    low = text.lower()
    services = [k for k, r in SERVICES.items() if re.search(r, low)]
    money = re.search(
        r"(?:₹|inr|rs\.?|budget(?: is| of|:)?|have)\s*([\d,]+(?:\.\d+)?)\s*(lakh|lac|k\b)?",
        low,
    )
    budget = None
    if money and re.search(r"\d", money[1]):
        value = (
            float(money[1].replace(",", ""))
            * {None: 1, "k": 1000, "lakh": 100000, "lac": 100000}[money[2]]
        )
        if 0 < value <= 10**9:
            budget = round(value)
    date = re.search(r"\b(\d{1,3})\s*(day|week|month|din|dinon|రోజు)", low)
    days = int(date[1]) * {"week": 7, "month": 30}.get(date[2], 1) if date else None
    if "next week" in low:
        days = 7
    if "tomorrow" in low:
        days = 1
    authority = None
    if re.search(
        r"\b(owner|co-founder|founder|ceo|director|i own|i approve|i decide|i run|i sign off)\b",
        low,
    ):
        authority = True
    if re.search(
        r"(?:not (?:the |an? )?(?:owner|decision|founder)|my (?:boss|manager) (?:decides|approves)|need approval)",
        low,
    ):
        authority = False
    company = re.search(
        r"\b(?:at|for|from|of|company:|run|own)\s+([A-Z][A-Za-z0-9&-]+(?: [A-Z][A-Za-z0-9&-]+){0,2})\b",
        text,
    )
    city = next((c for c in CITIES if re.search(r"\b" + c.lower() + r"\b", low)), None)
    org = (
        company[1]
        if company and company[1] not in CITIES + ["INR", "SEO", "CRM", "Google Meet"]
        else None
    )
    return dict(
        need=services,
        buying=[True, False],
        inr=[budget],
        days=[days],
        decision_maker=[authority],
        company=[org],
        location=[city],
    )


def choices(text):
    e = evidence(text)
    # A single explicit service is grounded. The model resolves multiple mentions.
    if not e["need"]:
        e["need"].append(None)
    return e


def grammar(options):
    q = lambda x: json.dumps(x, ensure_ascii=False)
    parts = [q("{")]
    for i, (key, vals) in enumerate(options.items()):
        parts.append(q(("," if i else "") + q(key) + ":"))
        parts.append("(" + " | ".join(q(q(v)) for v in vals) + ")")
    return "root ::= " + " ".join(parts + [q("}")])


def prompt(text, version, options):
    if version not in ("v1", "v2"):
        raise ValueError("unknown prompt")
    system = (ROOT / "prompts" / (version + ".txt")).read_text(encoding="utf8").strip()
    data = json.dumps(
        {"message": text, "choices": options}, ensure_ascii=False
    ).replace("<", r"\u003c")
    return f"<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n{data}<|im_end|>\n<|im_start|>assistant\n"


def fingerprint(text, version):
    return hashlib.sha256(prompt(text, version, choices(text)).encode()).hexdigest()


@lru_cache(maxsize=1)
def recordings():
    p = ROOT / "evaluation" / "recordings.json"
    return json.loads(p.read_text()) if p.exists() else {}


class Extractor:
    def __init__(self, path=None):
        self.lock = threading.Lock()
        self.model = None
        if path:
            from llama_cpp import Llama

            self.model = Llama(
                model_path=str(path),
                n_ctx=2048,
                n_threads=4,
                n_threads_batch=5,
                seed=41,
                verbose=False,
            )
        self.mode = "live" if self.model else "replay"

    def generate(self, text, version, options, repair):
        if self.model is None:
            record = recordings().get(fingerprint(text, version))
            if not record:
                raise LookupError("No recorded extraction")
            return json.dumps(record), 0, 0
        from llama_cpp import LlamaGrammar, StoppingCriteriaList

        request = prompt(text, version, options)
        if repair:
            request = request.replace(
                "Return only JSON.",
                "Repair the invalid output. Use only supplied field values and output valid JSON.",
            )
        with self.lock:
            end = time.monotonic() + 20
            result = self.model(
                request,
                grammar=LlamaGrammar.from_string(grammar(options), verbose=False),
                temperature=0,
                max_tokens=128,
                stop=["<|im_end|>"],
                stopping_criteria=StoppingCriteriaList(
                    [lambda *_: time.monotonic() > end]
                ),
            )
            if time.monotonic() > end:
                raise TimeoutError()
        return (
            result["choices"][0]["text"],
            result["usage"]["prompt_tokens"],
            result["usage"]["completion_tokens"],
        )

    def extract(self, text, version):
        text = mask(clean(text))[:750]
        options = choices(text)
        audit = {
            "model": MODEL,
            "mode": self.mode,
            "prompt": version,
            "attempts": 0,
            "errors": [],
            "input_tokens": 0,
            "output_tokens": 0,
        }
        for attempt in range(2):
            audit["attempts"] += 1
            try:
                raw, n, m = self.generate(text, version, options, bool(attempt))
                audit["input_tokens"] += n
                audit["output_tokens"] += m
                value = Facts.model_validate_json(
                    raw.strip()
                    .removeprefix(chr(96) * 3 + "json")
                    .removesuffix(chr(96) * 3)
                    .strip()
                )
                data = value.model_dump()
                if any(v not in options[k] for k, v in data.items()):
                    raise ValueError("Unsupported fact")
                audit["output"] = data
                return data, audit
            except (
                ValueError,
                ValidationError,
                TimeoutError,
                RuntimeError,
                LookupError,
                OSError,
            ) as err:
                audit["errors"].append(type(err).__name__)
                if isinstance(err, LookupError):
                    break
        return {}, audit
