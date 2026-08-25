from fastapi import APIRouter, Depends, HTTPException, status

from app.db.supabase_client import get_anon_client
from app.schemas.auth import (
    SignupRequest, SignupResponse,
    LoginRequest, LoginResponse,
    ForgotPasswordRequest, SessionResponse,
)
from app.utils.auth_dependency import get_current_user, AuthedUser
from app.db.supabase_client import get_user_scoped_client

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=SignupResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest):
    client = get_anon_client()
    result = client.auth.sign_up({
        "email": payload.email,
        "password": payload.password,
        "options": {"data": {"full_name": payload.full_name}},
    })
    if result.user is None:
        raise HTTPException(status_code=400, detail={"error": {"code": "SIGNUP_FAILED", "message": "Could not create account"}})
    return SignupResponse(user_id=result.user.id, email=payload.email)


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest):
    client = get_anon_client()
    try:
        result = client.auth.sign_in_with_password({"email": payload.email, "password": payload.password})
    except Exception:
        raise HTTPException(status_code=401, detail={"error": {"code": "INVALID_CREDENTIALS", "message": "Email or password is incorrect"}})

    if result.session is None:
        raise HTTPException(status_code=401, detail={"error": {"code": "INVALID_CREDENTIALS", "message": "Email or password is incorrect"}})

    return LoginResponse(
        access_token=result.session.access_token,
        refresh_token=result.session.refresh_token,
        user_id=result.user.id,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(user: AuthedUser = Depends(get_current_user)):
    client = get_user_scoped_client(user.access_token)
    client.auth.sign_out()
    return None


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest):
    client = get_anon_client()
    client.auth.reset_password_email(payload.email)
    return {"message": "Reset email sent"}


@router.get("/session", response_model=SessionResponse)
def session(user: AuthedUser = Depends(get_current_user)):
    client = get_user_scoped_client(user.access_token)
    profile = client.table("profiles").select("onboarding_complete").eq("id", user.user_id).maybe_single().execute()
    onboarding_complete = bool(profile.data["onboarding_complete"]) if profile.data else False
    return SessionResponse(authenticated=True, user_id=user.user_id, onboarding_complete=onboarding_complete)
