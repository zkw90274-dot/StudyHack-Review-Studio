"""Quality-gate proof for the self-authored competition demo course."""

from __future__ import annotations

import json
from collections import Counter

import pytest

from deeptutor.review.demo_content import build_demo_specs
from deeptutor.review.qa import run_gates, unbalanced_math_delimiters

EXPECTED_IDS = ["demo-sampling", "demo-aliasing", "demo-reconstruction"]
EXPECTED_TITLES = [
    "抽样与重建 · 采样定理",
    "抽样与重建 · 混叠",
    "抽样与重建 · 重建与零阶保持",
]
EXPECTED_GATES = {
    "G1-schema",
    "G2-sources",
    "G3-math-escape",
    "G10-math-balance",
    "G4-answer-key",
    "G9-parameter-feasibility",
    "G6-injection",
    "G8-offline",
}


def _dump_strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        strings: list[str] = []
        for child in value.values():
            strings.extend(_dump_strings(child))
        return strings
    if isinstance(value, (list, tuple)):
        strings = []
        for child in value:
            strings.extend(_dump_strings(child))
        return strings
    return []


def _failure_text(spec, report) -> str:
    lines = [f"spec {spec.id}: quality gates failed"]
    for gate in report.gates:
        if gate.passed:
            continue
        lines.append(f"  {gate.gate}: {gate.message}")
        lines.extend(f"    {detail}" for detail in gate.details)
    return "\n".join(lines)


def test_build_demo_specs_shape() -> None:
    specs = build_demo_specs()
    assert [spec.id for spec in specs] == EXPECTED_IDS
    assert [spec.title for spec in specs] == EXPECTED_TITLES

    all_items = [item for spec in specs for item in spec.items]
    assert len(all_items) == 18
    kinds = Counter(item.kind for item in all_items)
    assert kinds == {"single_choice": 10, "short_answer": 6, "numeric": 2}

    figures = [figure for spec in specs for figure in spec.figures]
    assert len(figures) == 2
    assert all(figure.kind == "plot" for figure in figures)
    assert all(figure.points for figure in figures)
    assert all(not figure.tikz and not figure.svg for figure in figures)

    for spec in specs:
        assert spec.language == "zh"
        assert spec.plan.daily_minutes == 8
        assert spec.plan.target_retention == 0.9
        assert spec.plan.timezone == "Asia/Shanghai"
        assert 4 <= len(spec.concepts) <= 6
        assert len(spec.items) == 6
        assert len(spec.sections) == 1
        assert spec.sections[0].id == f"sec-{spec.id}"
        assert spec.sections[0].title == spec.title
        assert len(spec.sources) == 1

        source = next(iter(spec.sources.values()))
        assert source.id == f"demo:{spec.id}"
        assert source.kind == "doc"
        assert source.title == "自编样课"
        assert source.kb == "demo-sample"
        assert source.ref == spec.id
        assert source.snippet.strip()


def test_demo_specs_pass_every_quality_gate() -> None:
    specs = build_demo_specs()
    for spec in specs:
        report = run_gates(spec)
        assert report.passed, _failure_text(spec, report)

        by_gate = {gate.gate: gate for gate in report.gates}
        assert EXPECTED_GATES <= set(by_gate)
        for gate_name in sorted(EXPECTED_GATES):
            gate = by_gate[gate_name]
            assert gate.passed, (
                f"spec {spec.id}: {gate.gate} failed: {gate.message}\n"
                + "\n".join(f"  {detail}" for detail in gate.details)
            )


def test_demo_items_have_sources_and_answers() -> None:
    for spec in build_demo_specs():
        source_ids = set(spec.sources)
        concept_ids = {concept.id for concept in spec.concepts}

        for concept in spec.concepts:
            assert concept.coverage == "kb"
            assert concept.knowledge_type == "concept"
            assert concept.source_ids
            assert set(concept.source_ids) <= source_ids
            assert concept.name and "。" not in concept.name
            for formula in concept.formulas:
                assert formula.source_ids or concept.source_ids

        item_ids = {item.id for item in spec.items}
        block_item_ids = {
            block.item_id
            for section in spec.sections
            for block in section.blocks
            if getattr(block, "kind", "") == "item"
        }
        assert block_item_ids == item_ids

        for item in spec.items:
            assert item.source_ids
            assert set(item.source_ids) <= source_ids
            assert item.concept_ids
            assert set(item.concept_ids) <= concept_ids

            if item.kind == "single_choice":
                index = item.answer.choice_index
                assert index is not None
                assert 0 <= index < len(item.options)
                assert item.options[index].text in item.explanation
            elif item.kind == "numeric":
                assert item.answer.value is not None
            elif item.kind == "short_answer":
                assert item.answer.text.strip()
            else:  # pragma: no cover - the demo declares the three kinds above
                pytest.fail(f"unexpected item kind {item.kind!r}")


def test_demo_math_and_offline_hygiene() -> None:
    for spec in build_demo_specs():
        dumped = spec.model_dump(mode="json", exclude={"quality"})
        texts = _dump_strings(dumped)

        for text in texts:
            assert unbalanced_math_delimiters(text) == [], (
                f"spec {spec.id}: unbalanced math delimiters in {text!r}"
            )
            assert "//" not in text, f"spec {spec.id}: external URL in {text!r}"
            lowered = text.casefold()
            assert "<script" not in lowered
            assert "javascript:" not in lowered

        # The serialized payload is valid JSON and stays self-contained.
        assert json.loads(json.dumps(dumped, ensure_ascii=False))
