"""Dual-mode runtime (`local` deterministic SQLite vs `gcp` ADK + MCP Toolbox)."""

from __future__ import annotations

import asyncio
import os
from typing import Any

from finguard_agent.local_engine import FinGuardLocalEngine


def get_mode() -> str:
    return os.environ.get("FINGUARD_MODE", "local").strip().lower()


def extract_non_thought_text(parts: list[Any]) -> list[str]:
    """Filter out Gemini thinking traces (`thought=True`) from response parts."""
    return [
        p.text
        for p in parts
        if getattr(p, "text", None) and not getattr(p, "thought", False)
    ]


def run_agent_turn(prompt: str, engine: FinGuardLocalEngine | None = None) -> dict[str, Any]:
    """Execute one user prompt in either local or GCP ADK mode."""
    if get_mode() != "gcp":
        eng = engine or FinGuardLocalEngine()
        return eng.answer_prompt(prompt)

    return asyncio.run(_run_gcp_adk_turn(prompt))


async def _run_gcp_adk_turn(prompt: str) -> dict[str, Any]:
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai import types
    from finguard_agent.agent import build_root_agent

    agent = build_root_agent()
    session_service = InMemorySessionService()
    session = await session_service.create_session(app_name="finguard", user_id="operator")
    runner = Runner(agent=agent, app_name="finguard", session_service=session_service)

    chunks: list[str] = []
    checks = 0
    content = types.Content(role="user", parts=[types.Part.from_text(text=prompt)])
    async for event in runner.run_async(user_id="operator", session_id=session.id, new_message=content):
        if getattr(event, "get_function_calls", None):
            checks += len(event.get_function_calls() or [])
        ev_content = getattr(event, "content", None)
        if ev_content and getattr(ev_content, "parts", None):
            text_parts = extract_non_thought_text(ev_content.parts)
            if text_parts and (not hasattr(event, "is_final_response") or event.is_final_response()):
                chunks.append("\n".join(text_parts))

    return {
        "agent": "Operations Lead · ADK + MCP",
        "text": "\n\n".join(c.strip() for c in chunks if c.strip()) or "Processed request.",
        "checks": checks,
    }
