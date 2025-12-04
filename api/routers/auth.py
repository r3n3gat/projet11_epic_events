from __future__ import annotations
from fastapi import APIRouter, HTTPException, status
from epic_events.core.auth import encode_token  # << corrige import
from epic_events.services.users import check_credentials
from epic_events.api.schemas import LoginRequest, TokenResponse

router = APIRouter()

@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest):
    user = check_credentials(payload.email, payload.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = encode_token(str(user.id))
    return TokenResponse(access_token=token)
