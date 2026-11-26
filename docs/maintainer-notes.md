# Maintainer notes

Architecture invariants, packaging checks and known limits for the standalone
StudyHack Review Studio project. Start with [README.md](../README.md) and
[README.dev.md](../README.dev.md).

## What this package is

- A standalone Python distribution named `deeptutor-review`, with the
  `deeptutor-review-mcp` console command.
- Twenty MCP tools over one local `ReviewService`, plus JSON/HTML MCP resources.
- A vendored minimal scheduler and model layer. Review behavior does not require
  the DeepTutor core distribution.
- SQLite schema v9, existing `ReviewSpec` JSON, append-only review events and
  self-assessment ratings (`again` / `hard` / `good`).
- Optional OpenAI-compatible generation from local Markdown/text knowledge bases.
  Review, scheduling and offline export work without a model.

The `deeptutor` top-level namespace is retained for data and tool compatibility.
Do not co-install this distribution with DeepTutor core in one virtual environment.

## Layout

| Path | Contents |
|---|---|
| `src/deeptutor/review/` | service layer, API, MCP server, templates and export |
| `src/deeptutor/review/agent_tools.py` | the twenty MCP tool definitions and handlers |
| `src/deeptutor/review/mcp_server.py` | stdio / Streamable HTTP entry point |
| `src/deeptutor/review/mcp_resources.py` | figure-index and offline-HTML resources |
| `src/deeptutor/learning/` | local scheduling and model primitives |
| `src/deeptutor/services/` | standalone paths and OpenAI-compatible LLM client |
| `src/deeptutor/agents/question/` | local chapter reader and generation coordinator |
| `src/deeptutor/modules/manifests/review.json` | shipped compatibility manifest |
| `tests/` | source-tree and installed-wheel regression tests |
| `examples/demo/` | fixture seeder and real stdio MCP smoke test |

## Invariants

- Tool names, JSON Schemas and structured outputs come from the same tool
  definitions; do not create a second hand-written MCP schema.
- Review events are append-only. Scheduling state is derived from those events,
  except for an explicitly configured optional Mastery snapshot.
- The learner supplies every rating. The server never grades answer text.
- Today queues hide answers and explanations; reveal goes through `review_reveal`.
- Export is deterministic for the same spec, state, time and options. Pages have
  no external assets, use a restrictive CSP and inline static SVG diagrams.
- Generated HTML is a build artifact. Fix the generator, template or source data
  instead of editing the output.
- MCP 1.30 and 2.3 registration, exception and model-field branches must both
  keep passing.

## Packaging

`setup.cfg` supplies the local wheel build tag. The version is `1.7.3`; there is
no core-version gate in the standalone runtime.

```bash
python -m pip wheel . --no-deps -w dist
python scripts/install-review.py dist/deeptutor_review-1.7.3-8-py3-none-any.whl --dry-run
python scripts/install-review.py dist/deeptutor_review-1.7.3-8-py3-none-any.whl
```

The installer rejects wheels that declare external `deeptutor*` distributions.
A delivery check must use a normal wheel install, not only an editable source
checkout.

## Optional integrations

Mastery projection, calendar/task-board synchronization, Co-Writer notes and a
host web UI are adapters, not installation requirements. Missing adapters must
degrade to local review state or an explicit unavailable status. Book import
likewise needs an externally supplied `deeptutor.book.storage.BookStorage`; the
minimal local book models only support deterministic import data structures.

## Known limits

- Single tenant: one instance serves one learner; there is no multi-user ownership model.
- Plans schedule chapters, not individual knowledge points.
- Large formula-heavy packs may be slow to print on mobile browsers.
- TikZ rendering needs `xelatex` and `pdftocairo`; otherwise export shows a visible warning.
- The bundled FastAPI app is an unauthenticated API, not a complete web frontend.
  Bind it to loopback only or put it behind an authenticated reverse proxy.
  `review_export_link` may instead point at an authenticated DeepTutor host; a
  returned URL does not prove reachability or authorisation.

## Verification checklist

```bash
# Source-tree workflow (editable install)
python -m pytest -q --ignore=tests/test_installed_source.py
python scripts/sync_skill_doc.py --check

# Normal-wheel acceptance in a separate environment
python -m pip check
python scripts/sync_skill_doc.py --check
deeptutor-review-mcp --check
python examples/demo/smoke.py
python -m pytest -q
```

The smoke script starts the installed `deeptutor.review.mcp_server` module over
stdio; the console `--check` is a separate installation/capability check. Run the
focused MCP tests under both MCP 1.30 and 2.3 after transport changes. See
[testing.md](maintainer/testing.md) for isolation and the full wheel procedure.
