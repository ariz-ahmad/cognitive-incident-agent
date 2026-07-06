"""Shared helper for connecting to Project A's retrieval MCP server
(agents-sdk-rag-assistant's `rag-retrieval-mcp`) from this project.

This is the concrete link between the two projects: this agent doesn't have
its own copy of the Agents SDK docs or its own vector store. It connects, at
runtime, to the same MCP server the RAG platform project publishes, over the
same protocol any other MCP client would use.

That server reads its corpus/vector-store location from the RAG_DATA_DIR
env var (defaulting to the current working directory). Since the two
projects are meant to be cloned as sibling folders, we default to that
sibling path here and let RAG_DATA_DIR override it for other layouts.
"""

import os
from pathlib import Path

from agents.mcp import MCPServerStdio, MCPServerStdioParams

DEFAULT_SIBLING_PATH = Path(__file__).resolve().parent.parent / "agents-sdk-rag-assistant"


def make_retrieval_server() -> MCPServerStdio:
    data_dir = os.environ.get("RAG_DATA_DIR", str(DEFAULT_SIBLING_PATH))
    return MCPServerStdio(
        name="Agents SDK Docs Retrieval",
        params=MCPServerStdioParams(
            command="rag-retrieval-mcp",
            args=[],
            env={**os.environ, "RAG_DATA_DIR": data_dir},
        ),
    )
