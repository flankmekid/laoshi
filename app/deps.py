"""Shared FastAPI dependencies for app-wide services (set up in main.lifespan)."""

from fastapi import Request

from app.llm.base import LLMProvider
from app.speech.service import VoiceService


def get_llm(request: Request) -> LLMProvider:
    return request.app.state.llm


def get_voice(request: Request) -> VoiceService:
    return request.app.state.voice
