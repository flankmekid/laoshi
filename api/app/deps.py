from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.concurrency import run_in_threadpool

from app.auth import AuthError, AuthUser
from app.services.llm import LLMClient
from app.services.usage import bill_to

_bearer = HTTPBearer(auto_error=False)


async def current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> AuthUser:
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="sign in required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        user = await run_in_threadpool(
            request.app.state.verifier.verify, credentials.credentials
        )
    except AuthError as e:
        raise HTTPException(
            status_code=401,
            detail="invalid or expired session",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e
    bill_to(user.id)
    return user


def require_llm(request: Request) -> LLMClient:
    llm = getattr(request.app.state, "llm", None)
    if llm is None:
        raise HTTPException(
            status_code=503,
            detail="LLM is not configured (set DEEPSEEK_API_KEY)",
        )
    return llm


def require_vision(request: Request) -> LLMClient:
    vision = getattr(request.app.state, "vision", None)
    if vision is None:
        raise HTTPException(
            status_code=503,
            detail="Qwen vision is not configured (set QWEN_API_KEY)",
        )
    return vision
