# Prompt source review

Reviewed source: [thandanh83-sys/Prompt](https://github.com/thandanh83-sys/Prompt), main commit `b7d73c10b95bd5359ace43fb0f4505da8e114cc5`.

## Reusable AI-related logic

| Source file | Functionality | OpenMind disposition |
|---|---|---|
| `rules_v38.py` | Task classification, technique detection, rubric catalog, 11-section rewrite contract, configuration validation | Adapted into `library/prompt_engineering/prompt_linter/rules_v38.py` |
| `error_rules.py` | Structured error taxonomy, evidence rules, severity metadata, correction hints | Adapted into `library/prompt_engineering/prompt_linter/error_rules.py` |
| `validator.py` | Score validation, report schema validation, evidence checks, rewrite checks, weighted scoring | Adapted into `library/prompt_engineering/prompt_linter/validator.py` |
| `main.py` | Web backend, request validation, JSON extraction, provider call, persistence, admin endpoints | Not imported or enabled; provider and service integrations are intentionally excluded |
| `schema.sql` | Hosted history and admin-log database schema | Not activated; database choice belongs to a separate OpenMind storage adapter |
| HTML files | Admin/library/profile/landing interfaces | UI, not an AI engine or reusable reasoning component for this library |
| `tests/test_validator.py` | Tests for classification, validation, and scoring | Replaced with package-local standard-library tests; corrected the valid-report fixture to include the required `identified_domain` field |

## External service/API audit

The source `main.py` constructs a Groq client and calls its chat-completions endpoint in `call_llm`. It also optionally creates a Supabase client for history and admin-log persistence. `requirements.txt` lists the Groq and Supabase SDKs, and also lists `google-generativeai`; the reviewed `main.py` does not import that Google SDK.

These are source-project integrations, not OpenMind-native intelligence. OpenMind does not import or execute this source `main.py`. The adapted Prompt Linter package has no provider SDK, API key, HTTP client, database SDK, or network call.

The source snapshot remains under `sources/prompt-quality-evaluation/` for reference and provenance; it is not scanned as an executable component. Do not add the source `main.py` or its provider-dependent requirements to the active library.

## Scope and known boundary

The imported deterministic layer can classify prompts, select rubrics, describe error rules, validate structured reports, and calculate weighted scores. The original generative evaluation/rewrite step depends on a language model. That step has **not** been replaced with a fake deterministic implementation. OpenMind must implement its own inference/reasoning system before claiming end-to-end autonomous prompt evaluation and rewriting.

The Python package remains a provider-independent module. A separate `Prompt Linter Agent` now exposes its local operations through the OpenMind Agent Registry using the `Local Python Runtime Adapter`. The bridge accepts only four allowlisted operations, launches a repository-local Python file without a shell, uses JSON stdin/stdout, limits payload/output size and execution time, and does not install dependencies. The current bridge code makes no network requests. The adapter is not an OS sandbox, so bridge code must be reviewed before enabling. This makes classification, contract preparation, report validation/scoring and rule lookup callable as local agent capabilities. It does **not** make the generative scoring/rewrite stage autonomous; a future OpenMind-native reasoning system must supply that report.

The source `main.py` remains excluded. Its Groq and Supabase integrations are not copied into the active library. The Python bridge imports only OpenMind's local package and Python standard library.
