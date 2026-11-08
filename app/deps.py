"""Shared FastAPI dependencies for app-wide services (set up in main.lifespan)."""

from fastapi import Request

from app.llm.base import LLMProvider


def get_llm(request: Request) -> LLMProvider:
    return request.app.state.llm
