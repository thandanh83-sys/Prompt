# Task-Bot Profiles — Reference Only

**Status: FROZEN.** OpenMind no longer runs independent task bots.

Nine profiles remain in `agents/bots/registry.json` as historical role descriptions and research references. Their Skill and Prompt files are retained as documentation and training/evaluation material; they are not executable bot sessions.

## Current architecture

```text
Text request
    |
OpenMindGenerativeRuntime
    |
One OpenMindMaster
    |
One OM-0 text model + shared context
    |
Deterministic capabilities / knowledge / memory
    |
Policy, authorization and approved HostAgent execution
    |
One response
```

## Runtime constraints

- `UnifiedBotRuntime` is disabled in the component catalog; constructing it returns `SINGLE_INTELLIGENCE_ONLY`.
- Bot profiles do not create sessions, model clients, message-bus participants, delegated runs or separate final answers.
- Explicit `botId` selection is rejected with `SINGLE_INTELLIGENCE_ONLY`.
- Voice Assistant and Multimodal Observer are frozen; audio, image and video are outside current scope.
- No task bot may invoke a separate generative model or external AI API.
- Deterministic capability handlers may be used by the single core only through their declared contracts and host policy.

Reopening this area requires a new architecture decision. It must preserve one intelligence core rather than reintroducing independent AIs.
