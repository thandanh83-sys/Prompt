# OpenMind inside Prompt

OpenMind OM-0 is the default first-party model backend for the Prompt Evaluator. The existing deterministic prompt classification, rubric weights, error taxonomy, report validation, rewrite structure, FastAPI routes and Supabase history integration remain the product-specific layer.

## Imported from OpenMind

- OM-0 model, tokenizer, training/evaluation pipeline, checkpoint inspection, private JSON-lines worker and read-only preflight.
- Native Prompt Linter reference implementation and agent adapter.
- Agent, bot, expert and AI resource registries.
- Prompt-linter specialist Skill/Prompt guidance, shared agent competencies and selected task-bot Skill/Prompt pairs.
- Network/proxy policy documentation and Vietnam protection configuration as reference-only material.

## Runtime modes

- `AI_BACKEND=openmind` (default): uses only the local OM-0 worker. It does not call Groq or silently fall back to a remote provider.
- `AI_BACKEND=groq`: optional compatibility mode for the pre-existing hosted backend. Install `requirements-groq.txt` and provide `GROQ_API_KEY`. This is not the default.

The local backend requires a trained checkpoint at `openmind/artifacts/openmind-om0.pt`, or a path supplied through `OPENMIND_CHECKPOINT`. The source repository does not contain trained weights. If the checkpoint is missing, the API returns HTTP 503 and reports the missing checkpoint; it never changes provider automatically.

## Windows setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -r openmind/requirements.txt
$env:AI_BACKEND = "openmind"
python openmind/foundation_models/om0_preflight.py
```

Train OM-0 only with an independently sourced corpus whose licensing, privacy and provenance have been reviewed and whose manifest is explicitly approved. The trainer intentionally blocks unapproved data. Keep model checkpoints out of Git.

Required application secrets remain server-side:
- `ADMIN_PASSWORD`
- `ADMIN_SECRET_TOKEN`

Optional local runtime settings:
- `OPENMIND_CHECKPOINT`
- `OPENMIND_PYTHON`
- `OPENMIND_DEVICE=auto|cpu|cuda|mps`
- `OPENMIND_START_TIMEOUT` (default 120 seconds)
- `OPENMIND_INFERENCE_TIMEOUT` (default 180 seconds)

## Integration boundary

The OpenMind Prompt Linter is imported under `openmind/prompt_engineering/prompt_linter/` as a separately namespaced reference implementation. Prompt's existing `rules_v38.py`, `error_rules.py` and `validator.py` remain authoritative for the current API response contract. No duplicate rubric silently replaces the production contract.

Registry entries preserve their upstream lifecycle status. Draft/reference-only bots and Skill/Prompt pairs are not activated automatically. The native model itself is experimental, byte-tokenized and untrained until a valid checkpoint is produced. No claim of production-level language quality is made.

See `reference/` for upstream registries, prompts, skills, architecture and proxy-policy snapshots.


## Current blocking model limitation

OM-0's current training CLI default context is 128 tokens, while Prompt's full rubric and system instructions are substantially longer. The current local bridge is therefore an integration scaffold, not a validated end-to-end evaluator. Before real evaluation, increase and test the context window, improve the tokenizer for Vietnamese/English, instruction-tune on approved data, and pass held-out JSON-contract evaluation.
