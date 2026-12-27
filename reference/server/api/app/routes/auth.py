from fastapi import APIRouter, Depends, Header, HTTPException

from ..repository import repository
from ..schemas import AuthToken, LoginRequest, UserSummary

router = APIRouter(prefix="/auth", tags=["auth"])


def current_user(authorization: str | None = Header(default=None)) -> UserSummary:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1]
    user = repository.user_for_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user


@router.post("/login", response_model=AuthToken)
async def login(payload: LoginRequest) -> AuthToken:
    return repository.login(payload.email)


@router.get("/me", response_model=UserSummary)
async def me(user: UserSummary = Depends(current_user)) -> UserSummary:
    return user
