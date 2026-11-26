"""Standalone chapter question generator over local text/markdown sources."""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Any

from deeptutor.services.path_service import get_path_service

_MAX_SOURCE_CHARS = 60_000
_TEXT_SUFFIXES = {".md", ".markdown", ".txt"}


def _tokens(chapter: str) -> list[str]:
    tokens = [part for part in re.split(r"[_\-\s]+", chapter) if part]
    match = re.search(r"(?:第\s*)?(\d+)\s*(?:章|讲|课)", chapter)
    if match:
        tokens.append(match.group(1))
    match = re.search(r"(?i)ch\s*(\d+)", chapter)
    if match:
        tokens.append(match.group(1))
    return list(dict.fromkeys(tokens))


def _source_text(kb_name: str, chapter: str) -> str:
    if not kb_name or kb_name in {".", ".."} or "/" in kb_name or "\\" in kb_name:
        raise ValueError(f"invalid knowledge base name: {kb_name!r}")
    raw = get_path_service().get_knowledge_bases_root() / kb_name / "raw"
    if not raw.is_dir():
        raise FileNotFoundError(f"knowledge base not found: {kb_name}")
    tokens = _tokens(chapter)
    selected: list[tuple[int, Path]] = []
    for path in raw.iterdir():
        if not path.is_file() or path.suffix.lower() not in _TEXT_SUFFIXES:
            continue
        name = path.stem.lower()
        score = sum(1 for token in tokens if token.lower() in name)
        if score:
            selected.append((score, path))
    if not selected:
        raise ValueError(f"chapter {chapter!r} has no text/markdown sources")
    selected.sort(key=lambda entry: (-entry[0], entry[1].name))
    parts: list[str] = []
    remaining = _MAX_SOURCE_CHARS
    for _, path in selected:
        text = path.read_text(encoding="utf-8", errors="replace").strip()
        if not text:
            continue
        block = f"来源：{path.name}\n{text}"
        if len(block) > remaining:
            block = block[:remaining]
        parts.append(block)
        remaining -= len(block)
        if remaining <= 0:
            break
    return "\n\n".join(parts)


def _parse_payload(text: str) -> dict[str, Any]:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start < 0 or end < start:
            raise ValueError("LLM did not return JSON") from None
        payload = json.loads(cleaned[start : end + 1])
    if not isinstance(payload, dict):
        raise ValueError("LLM JSON must be an object")
    return payload


class AgentCoordinator:
    def __init__(self, *, kb_name: str, language: str, output_dir: str | Path) -> None:
        self.kb_name = kb_name
        self.language = language
        self.output_dir = Path(output_dir)

    async def generate_from_topic(
        self,
        *,
        user_topic: str,
        num_questions: int,
        difficulty: str = "",
        question_types: list[str] | None = None,
    ) -> dict[str, Any]:
        from deeptutor.services.llm.client import get_llm_client

        source = _source_text(self.kb_name, user_topic)
        kinds = question_types or ["choice", "written"]
        system = (
            "你是严谨的课程命题助手。只能依据给定课程材料，不得补充材料中没有的事实。"
            "输出必须是 JSON，不要 Markdown。题目、答案和解析使用中文，数学公式用 $...$。"
        )
        prompt = (
            f"章节：{user_topic}\n数量：{num_questions}\n题型：{', '.join(kinds)}\n"
            f"难度：{difficulty or '中等'}\n\n"
            "请返回 {\"results\":[{\"qa_pair\":{...}}]}。每个 qa_pair 包含 question、"
            "question_type(choice 或 written)、options([{\"label\":\"A\",\"text\":\"...\"}])、"
            "correct_answer、explanation、difficulty、concentration。选择题正确答案必须是选项字母。\n\n"
            f"课程材料：\n{source}"
        )
        text = await asyncio.to_thread(get_llm_client().complete_sync, prompt, system)
        payload = _parse_payload(text)
        results = payload.get("results")
        if not isinstance(results, list) or not results:
            raise ValueError("LLM returned no question results")
        payload["results"] = results[:num_questions]
        payload.setdefault("success", True)
        return payload
