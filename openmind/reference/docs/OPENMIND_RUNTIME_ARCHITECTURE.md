# OpenMind — Runtime Architecture (Historical Reference)

> **Current canonical design:** [Single Intelligence Architecture](SINGLE_INTELLIGENCE_ARCHITECTURE.md). This document previously described a collaboration map and multi-agent target architecture. It is retained only as historical design material.

## Current runtime

OpenMind now runs one `OpenMindMaster`, one native local `openmind-om0` model and one shared conversation context. Deterministic capability tools, knowledge and memory can support the same core. Tool execution remains behind host authorization, policy, approval and HostAgent.

## Disabled legacy paths

The following designs described elsewhere in this historical document are not active and must not be re-enabled by following its old diagrams or setup instructions:

- Master Council, specialist/secondary Masters and independent Master failover;
- independent task-bot execution and bot-to-bot collaboration;
- image, audio and video processing, including speech adapters, VLMs and media routing;
- external/remote model providers, hosted inference APIs or model fallback.

The legacy Master Council/network APIs reject use with `SINGLE_INTELLIGENCE_ONLY`. Task bots are reference-only and `UnifiedBotRuntime` is disabled. Audio/image/video are frozen and are not part of current product scope.

## Verified limits

The repository includes OM-0 source and training code, but no trained general-purpose checkpoint. The existence of architecture diagrams, manifests, adapters, catalog entries or tests does not prove trained-model quality, a configured target host, production readiness or full offline behavior.
