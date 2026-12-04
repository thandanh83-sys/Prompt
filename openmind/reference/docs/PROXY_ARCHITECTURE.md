# Model Inference Architecture — Native Local Only

> **Local-only decision:** model gateways and remote model providers are retired
> from the canonical runtime. The OpenMind model path is the native OM-0 worker
> in-process/private-stdio path; this document covers only non-model application
> ingress and security policy. It is not permission to add an AI API endpoint.

## Scope

This document describes **model inference inside OpenMind**, not every network integration that may exist in the wider application. The canonical model runtime is local-only.

## Current verified inference path

1. Node.js runtime calls `createNativeOM0Provider()`.
2. The provider starts `om0_worker.py` with Python's isolated mode, no shell, a restricted process environment and private stdin/stdout pipes.
3. The worker loads the locally supplied `artifacts/openmind-om0.pt` checkpoint using OpenMind's own PyTorch model code.
4. Text and structured-plan requests are exchanged as bounded JSON Lines messages over the process pipe.
5. If the checkpoint, Python environment or PyTorch is unavailable, the provider fails closed. It does not fall back to HTTP or a hosted provider.

This is a private process transport, not a model API, HTTP endpoint or network proxy.

## Disabled model transports

The following legacy adapters are retired from the canonical runtime:

- OpenAI-compatible HTTP/HTTPS text provider, including loopback endpoints.
- Anthropic/Claude Messages provider.
- Hybrid MoE HTTP provider and HTTP server.
- Remote OpenAI-compatible vision, transcription and speech adapters.
- Local model HTTP gateway and OM-0 HTTP server.

Their compatibility exports fail closed instead of making requests. Do not restore them as a fallback.

## Application HTTP is a separate layer

The web application may expose its own HTTP routes for browser sessions, requests and file uploads. These routes terminate inside the OpenMind application and are not upstream model endpoints. The model inference path remains private stdio.

A browser UI hosted remotely still needs to reach the user's application host. For an entirely disconnected single-machine installation, package the UI and application runtime locally or use a local desktop shell.

## Non-model network dependencies

Authentication, OIDC discovery, approval verification, database access, package installation, source-code acquisition, news and web browsing are not model inference. Some current deployment templates still allow external identity/approval URLs and use PostgreSQL. A fully air-gapped deployment must replace those host security integrations with reviewed local implementations; do not bypass authentication or approval to remove their network use.

Dependency acquisition during installation/build is also separate from inference. For an offline build, pre-provision Node/Python packages, PyTorch wheels and OS packages in a controlled local mirror or cache.

## Offline acceptance

1. Install dependencies, checkpoint, and any required local speech binaries/weights before disconnecting.
2. Set `OPENMIND_PYTHON`, `OPENMIND_CHECKPOINT_PATH` and `OPENMIND_DEVICE`.
3. Remove legacy model URL, API key and model server token variables.
4. Disable network interfaces or enforce outbound deny at the host firewall.
5. Restart the application and run `npm --prefix library run ai:health` and `npm --prefix library run ai:ask -- "offline test"`.
6. Inspect Node/Python process network sockets and firewall counters. The successful model answer alone is not proof of zero egress.
7. Repeat with speech only when local whisper.cpp/Piper assets are installed. Vision is not accepted until a local vision backend passes a real offline test.

## Implementation boundary

`CATALOG/index.json` is the model/teacher metadata source. Only `openmind-om0` is registered as the canonical text model and local self-distillation teacher. The repository does not include a trained checkpoint or claim production model quality.
