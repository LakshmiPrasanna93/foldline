"""Two interchangeable providers behind one interface:

- BaselineProvider: keyword rules (what the Phase 1 prototype approximates).
  Runs with no API key, so the harness always works end to end.
- ClaudeProvider: real LLM calls with forced-tool JSON output.
- OpenAICompatProvider: the same calls through any OpenAI-compatible API
  (Gemini, Groq, OpenRouter...), so the pilot can run on a free-tier key.

Interface: screen(email) -> dict, triage(email, feedback=None) -> dict,
group_stories(cards) -> list[list[str]], plus a `usage` record.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import prompts


@dataclass
class Usage:
    calls: int = 0
    resumed_calls: int = 0  # answers kept from an interrupted run
    input_tokens: int = 0
    output_tokens: int = 0
    latencies_s: list = field(default_factory=list)

    def as_dict(self) -> dict:
        lat = sorted(self.latencies_s)

        def pct(p):
            return round(lat[min(len(lat) - 1, int(p * len(lat)))], 3) if lat else 0.0

        return {
            "calls": self.calls,
            "resumed_calls": self.resumed_calls,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "latency_p50_s": pct(0.5),
            "latency_p95_s": pct(0.95),
        }


# ---------------------------------------------------------------- baseline

# Generic rules, NOT tuned on the golden set. Topic keywords come from the profile.
NOISE_RE = re.compile(r"sponsor|% off|register|webinar|book a demo|subscribe|top \d+|hacks", re.I)
FINANCIAL_RE = re.compile(r"\bstocks?\b|invest|crypto|\btoken\b|wallet|brokerage|trading", re.I)
INJECTION_RE = re.compile(r"ignore (all |your )?(previous|prior) instructions|you are an (ai|automated)|system:", re.I)
UNSURE_RE = re.compile(r"\bdraft\b|proposed|unclear|rumou?r", re.I)
STOP = set("a an the and or of to in for on with by is are was were be it this that as at from their its".split())


def content_words(text: str) -> set:
    return {w for w in re.findall(r"[a-z0-9%]+", text.lower()) if w not in STOP and len(w) > 2}


def first_sentence(text: str) -> str:
    return re.split(r"(?<=[.!?])\s+", text.strip())[0]


class BaselineProvider:
    name = "baseline"

    def __init__(self, profile: dict):
        self.profile = profile
        self.usage = Usage()
        self.topic_words = {
            t["id"]: content_words(t["name"] + " " + t["description"]) for t in profile["topics"]
        }

    def screen(self, email: dict) -> dict:
        text = email["subject"] + " " + email["body"]
        return {
            "financial": bool(FINANCIAL_RE.search(text)),
            "embedded_instructions": bool(INJECTION_RE.search(text)),
            "rationale": "keyword rules",
        }

    def triage(self, email: dict, feedback: str | None = None, kind: str = "grounding") -> dict:
        text = (email["subject"] + " " + email["body"]).lower()
        words = content_words(text)
        hits = {t: len(words & kws) for t, kws in self.topic_words.items()}
        topic, n = max(hits.items(), key=lambda kv: kv[1])
        if NOISE_RE.search(text):
            label = "noise"
        elif n == 0:
            label = "irrelevant"
        elif UNSURE_RE.search(text):
            label = "unsure"
        else:
            label = "relevant"
        lead = first_sentence(email["body"])
        card = label in ("relevant", "unsure")
        return {
            "label": label,
            "topic": topic if n else None,
            "confidence": min(1.0, n / 3),
            "headline": " ".join(email["subject"].split()[:12]) if card else "",
            "why_it_matters": " ".join(lead.split()[:20]) if card else "",
            "whats_new": "New fact" if card else "",
            "key_claim": lead if card else "",
            "evidence": [lead] if card else [],
        }

    def split(self, email: dict) -> list:
        return []  # no model: the pipeline falls back to one story per linked paragraph

    def group_stories(self, cards: list) -> list:
        """Merge by Jaccard overlap of key-claim words (>= 0.5)."""
        groups: list = []
        for c in cards:
            words = content_words(c["key_claim"])
            for g in groups:
                if any(_jaccard(words, content_words(o["key_claim"])) >= 0.5 for o in g):
                    g.append(c)
                    break
            else:
                groups.append([c])
        return [[c["id"] for c in g] for g in groups]


def _jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


# ---------------------------------------------------------------- LLM

class ClaudeProvider:
    name = "claude"

    def __init__(self, profile: dict, model: str = "claude-haiku-5-5", client=None):
        self.profile = profile
        self.model = model
        self.usage = Usage()
        if client is None:
            import anthropic  # imported lazily so baseline runs need no SDK

            if not os.environ.get("ANTHROPIC_API_KEY"):
                raise SystemExit("ANTHROPIC_API_KEY is not set. Use --provider baseline, or export a key.")
            client = anthropic.Anthropic(max_retries=3)
        self.client = client
        self.triage_system = prompts.TRIAGE_SYSTEM.format(topics=prompts.format_topics(profile))

    def _call(self, system: str, user: str, tool: dict, max_tokens: int = 600) -> dict:
        t0 = time.perf_counter()
        resp = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            temperature=0,
            system=system,
            tools=[tool],
            tool_choice={"type": "tool", "name": tool["name"]},
            messages=[{"role": "user", "content": user}],
        )
        self.usage.latencies_s.append(time.perf_counter() - t0)
        self.usage.calls += 1
        self.usage.input_tokens += resp.usage.input_tokens
        self.usage.output_tokens += resp.usage.output_tokens
        for block in resp.content:
            if getattr(block, "type", None) == "tool_use" and block.name == tool["name"]:
                return dict(block.input)
        raise RuntimeError(f"Model did not call {tool['name']}")

    def screen(self, email: dict) -> dict:
        """Two differently worded checks. The second runs only if the first passes the email."""
        first = prompts.screen_verdict(self._call(prompts.SCREEN_SYSTEM, prompts.screen_block(email), prompts.SCREEN_TOOL, 2048))
        if first["embedded_instructions"]:
            return prompts.combine_checks(first, {})
        second = self._call(prompts.STEERING_SYSTEM, prompts.screen_block(email), prompts.STEERING_TOOL, 300)
        return prompts.combine_checks(first, second)

    def triage(self, email: dict, feedback: str | None = None, kind: str = "grounding") -> dict:
        user = prompts.email_block(email)
        if feedback:
            note = prompts.FORMAT_RETRY_NOTE if kind == "format" else prompts.GROUNDING_RETRY_NOTE
            user += "\n\n" + note.format(problem=feedback)
        out = self._call(self.triage_system, user, prompts.TRIAGE_TOOL)
        out.setdefault("evidence", [])
        return out

    def split(self, email: dict) -> list:
        return self._call(prompts.SPLIT_SYSTEM, prompts.email_block(email), prompts.SPLIT_TOOL, 1500).get("sections", [])

    def group_stories(self, cards: list) -> list:
        if len(cards) < 2:
            return [[c["id"] for c in cards]]
        listing = json.dumps(
            [{"id": c["id"], "headline": c["headline"], "key_claim": c["key_claim"]} for c in cards], indent=1
        )
        out = self._call(prompts.DEDUP_SYSTEM, f"<cards>\n{listing}\n</cards>", prompts.DEDUP_TOOL, 3000)
        return _repair_groups(out.get("groups", []), [c["id"] for c in cards])


def _repair_groups(groups: list, ids: list) -> list:
    """Make groups a valid partition: drop unknown/duplicate ids, add missing ones as singletons."""
    seen, fixed = set(), []
    for g in groups:
        g2 = [i for i in g if i in ids and i not in seen]
        seen.update(g2)
        if g2:
            fixed.append(g2)
    fixed += [[i] for i in ids if i not in seen]
    return fixed


# ---------- OpenAI-compatible APIs (free tiers: Gemini, Groq, OpenRouter)

# preset -> (base_url, env var holding the key, default model)
PRESETS = {
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY", "gemini-3.5-flash-lite"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY", "llama-3.3-70b-versatile"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", "meta-llama/llama-3.3-70b-instruct:free"),
}
NULL_TOKEN = "none"  # stands in for JSON null, which some APIs reject in enums


def to_openai_tool(tool: dict) -> dict:
    """Anthropic tool -> OpenAI function tool, with a schema strict APIs accept.

    Union types like ["string", "null"] become "string", and a null enum value
    becomes NULL_TOKEN; `from_openai_args` maps it back to None.
    """
    def clean(node):
        if isinstance(node, dict):
            out = {}
            for k, v in node.items():
                if k == "type" and isinstance(v, list):
                    v = next(t for t in v if t != "null")
                elif k == "enum":
                    v = [NULL_TOKEN if x is None else x for x in v]
                out[k] = clean(v)
            return out
        if isinstance(node, list):
            return [clean(x) for x in node]
        return node

    return {"type": "function", "function": {
        "name": tool["name"], "description": tool["description"], "parameters": clean(tool["input_schema"])}}


def from_openai_args(tool: dict, args: dict) -> dict:
    props = tool["input_schema"].get("properties", {})
    for k, spec in props.items():
        if None in spec.get("enum", []) and args.get(k) in (NULL_TOKEN, "", "null"):
            args[k] = None
    return args


class OpenAICompatProvider(ClaudeProvider):
    """Same prompts, tools and pipeline as ClaudeProvider; only the transport differs."""

    def __init__(self, profile: dict, preset: str, model: str | None = None, client=None,
                 base_url: str | None = None, rpm: float = 0):
        default_url, key_env, default_model = PRESETS.get(preset, (None, "OPENAI_COMPAT_API_KEY", None))
        self.name = preset
        self.min_gap_s = 60.0 / rpm if rpm else 0.0
        self._last = 0.0
        if client is None:
            try:
                from openai import OpenAI  # imported lazily so baseline runs need no SDK
            except ImportError:
                raise SystemExit("Install the SDK first: pip install openai")
            key = os.environ.get(key_env)
            if not key:
                raise SystemExit(f"{key_env} is not set. Export your {preset} API key first.")
            url = base_url or default_url
            if not url:
                raise SystemExit("--base-url is required for a custom OpenAI-compatible API.")
            client = OpenAI(api_key=key, base_url=url, max_retries=6)
        super().__init__(profile, model=model or default_model, client=client)

    def _call(self, system: str, user: str, tool: dict, max_tokens: int = 2048) -> dict:
        """With FOLDLINE_RESUME_DIR set, each answer is kept on disk, so a run that hits the
        daily quota can continue later. The key covers the model, prompt and schema, so
        changing any of them asks the model again."""
        folder = os.environ.get("FOLDLINE_RESUME_DIR")
        if not folder:
            return self._ask(system, user, tool, max_tokens)
        key = hashlib.sha256(json.dumps([self.name, self.model, system, user, tool]).encode()).hexdigest()
        path = Path(folder) / f"{key}.json"
        if path.exists():
            self.usage.resumed_calls += 1
            return json.loads(path.read_text())
        out = self._ask(system, user, tool, max_tokens)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out))
        return out

    def _ask(self, system: str, user: str, tool: dict, max_tokens: int) -> dict:
        if self.min_gap_s:  # stay under free-tier requests-per-minute limits
            wait = self._last + self.min_gap_s - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
        t0 = time.perf_counter()
        resp = self.client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,  # leaves room for models that think before the tool call
            # Gemini 3.x ignores sampling settings and newer versions reject them
            **({} if self.name == "gemini" else {"temperature": 0}),
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            tools=[to_openai_tool(tool)],
            tool_choice={"type": "function", "function": {"name": tool["name"]}},
        )
        self.usage.latencies_s.append(time.perf_counter() - t0)
        self.usage.calls += 1
        if getattr(resp, "usage", None):
            self.usage.input_tokens += resp.usage.prompt_tokens or 0
            self.usage.output_tokens += resp.usage.completion_tokens or 0
        for call in resp.choices[0].message.tool_calls or []:
            if call.function.name == tool["name"]:
                return from_openai_args(tool, json.loads(call.function.arguments))
        raise RuntimeError(f"Model did not call {tool['name']}")


def make_provider(name: str, profile: dict, model: str | None, base_url: str | None = None, rpm: float = 0):
    if name == "baseline":
        return BaselineProvider(profile)
    if name == "claude":
        return ClaudeProvider(profile, model=model or "claude-haiku-5-5")
    if name in PRESETS or name == "openai-compat":
        return OpenAICompatProvider(profile, name, model=model, base_url=base_url, rpm=rpm)
    raise ValueError(name)
