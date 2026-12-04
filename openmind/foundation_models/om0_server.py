#!/usr/bin/env python3
"""Deprecated OM-0 HTTP model server entrypoint.

OpenMind now loads the checkpoint in a private local worker process and sends
requests over stdin/stdout pipes. No HTTP inference listener is provided.
"""


def serve(_args) -> None:
    raise RuntimeError(
        "OM-0 HTTP inference server is retired. Start the native OpenMind runtime; "
        "it loads the checkpoint through a private stdio worker."
    )
