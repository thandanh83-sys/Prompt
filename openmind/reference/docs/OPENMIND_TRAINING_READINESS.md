# OpenMind OM-0 training readiness

This guide is the pre-training gate for the native, from-scratch OpenMind model.
It does not authorize training data, provision hardware, or claim that a model is
already trained.

## Machine profile supplied for the current setup

The operator reported Windows 11, 16 GiB RAM, no discrete GPU, and 128 GB free
storage. CPU model is not yet known.

This machine can prepare the repository, validate manifests, run unit tests, and
perform very small CPU smoke tests. It is not a suitable target for useful
large-scale language-model pretraining from random initialization. A small
configuration can prove that the pipeline works; it cannot prove assistant
quality.

Do not attempt a long training run on this machine before measuring CPU speed,
memory pressure, disk usage, and a short benchmark. Keep at least 20 GiB free
for the Python environment, temporary files, checkpoints, logs, and datasets.
This is a conservative operational reserve, not a model-size guarantee.

## 1. Prepare the environment (PowerShell)

From the repository root:

~~~powershell
git status --short
git pull --ff-only origin main

python --version
node --version
npm --prefix library test

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install torch

python -m unittest discover -s library/foundation_models -p 'test_*.py' -v
~~~

Install the PyTorch build appropriate for the installed Python and hardware. The
native model uses PyTorch for tensor operations and autograd; it does not use a
hosted inference API.

## 2. Run the read-only preflight

~~~powershell
python library/foundation_models/om0_preflight.py
~~~

To also validate a candidate corpus:

~~~powershell
python library/foundation_models/om0_preflight.py --data .\training-data\om0 --json .\training\reports\preflight.json
~~~

Exit code 2 means at least one gate is not satisfied. The tool does not modify
the manifest, download resources, initialize weights, or begin training.

## 3. Training-data gate

The checked-in training-data/om0/ corpus is intentionally blocked. Its source,
license/permission, training rights, and privacy review are not documented.
Do not edit its manifest to mark it approved.

Before training, prepare a corpus with:
- documented source and exact license or written permission;
- explicit permission for model training;
- privacy review and removal of unauthorized personal data;
- one UTF-8 .txt document per independently sourced document, or reviewed
  JSONL samples that meet the native teacher-provenance contract;
- an integrity manifest covering every selected file.

The trainer must keep documents on only one side of the train/validation split.
Do not put copies, translations, excerpts, or near-duplicates of the same source
document in different splits. Keep a separate untouched test set for final
evaluation.

## 4. First CPU smoke test

Only use an approved corpus. On CPU, begin with a small model and a very small
number of steps. This checks the code path, not model quality:

~~~powershell
python library/foundation_models/openmind_lm.py train --data .\path\to\approved-corpus --manifest .\path\to\approved-corpus\manifest.json --output .\artifacts\openmind\om0-smoke.pt --steps 10 --seq-len 64 --d-model 64 --layers 2 --heads 2 --kv-heads 1 --batch-size 1 --eval-every 5 --device cpu
~~~

If this run causes sustained memory pressure or takes too long, stop it. Do not
increase model size on the basis of a smoke-test checkpoint.

## 5. Evaluate a checkpoint on held-out data

Prepare a second corpus whose source documents are not present in the training
corpus. Give it its own approved manifest and keep it out of all training runs:

~~~powershell
python library/foundation_models/openmind_lm.py evaluate --checkpoint .\artifacts\openmind\om0-final.pt --data .\path\to\held-out-corpus --manifest .\path\to\held-out-corpus\manifest.json --device cpu --output .\training\evaluations\om0-held-out.json
~~~

The evaluator reports average next-token cross-entropy, perplexity, token count,
dataset fingerprint, and checkpoint SHA-256. It rejects an evaluation corpus
whose manifest fingerprint exactly matches the recorded training corpus. That
check cannot detect paraphrases, copied excerpts, or other semantic overlap;
source-level deduplication and a genuinely untouched test set are still required.

## 6. What must be completed before serious training

- A corpus with approved rights and privacy review.
- A tokenizer designed and evaluated for the target languages; the current
  byte tokenizer is simple but token-inefficient, especially for Vietnamese.
- Document-level train/validation/test separation and duplicate detection.
- A measured model configuration and compute budget.
- Stable checkpointing, resume verification, loss curves, and reproducible seeds.
- Independent evaluations for language, knowledge, mathematics, code,
  instruction following, robustness, and safety.
- A model card, dataset card, training report, checkpoint SHA-256, and offline
  runtime acceptance evidence.

## 7. Explicitly out of scope

No third-party checkpoint, hosted model API, or external model inference is used
to create OpenMind weights. External source code and research documents remain
reference material unless their license and a specific reuse decision are
reviewed. PyTorch is a numerical computing/autograd dependency, not a teacher
model or source of pretrained weights.

The current sparse-MoE and hybrid implementations are experiments, not the
canonical trainer/runtime. Do not switch the production model identity or
checkpoint format until a separate implementation, tests, and evaluation prove
the migration safe.
