import secrets
from typing import Annotated, Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import select

from app.api.deps import CurrentUserDep, RedisDep, SessionDep
from app.core.config import settings
from app.core.rate_limit import limiter
from app.core.security import (
    create_access_token,
    encrypt_token,
    get_password_hash,
    verify_password,
)
from app.models.user import GitHubAuthUrl, Token, User, UserPublic, UserRegister

router = APIRouter()


@router.post("/login/access-token", response_model=Token)
@limiter.limit("5/minute")
def login_access_token(
    request: Request,
    session: SessionDep,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Any:
    """OAuth2 compatible token login, retrieve an access token for future requests."""
    statement = select(User).where(User.email == form_data.username)
    user = session.exec(statement).first()

    if (
        not user
        or not user.hashed_password
        or not verify_password(form_data.password, user.hashed_password)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user",
        )

    access_token = create_access_token(subject=user.id)
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserPublic.model_validate(user),
    )


@router.post(
    "/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED
)
@limiter.limit("5/minute")
def register_user(
    request: Request,
    session: SessionDep,
    user_in: UserRegister,
) -> Any:
    """Register a new user with email and password."""
    statement = select(User).where(User.email == user_in.email)
    existing_user = session.exec(statement).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email already exists",
        )

    user = User(
        email=user_in.email,
        full_name=user_in.full_name,
        hashed_password=get_password_hash(user_in.password),
        is_active=True,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@router.get("/github/authorize", response_model=GitHubAuthUrl)
async def github_authorize(redis: RedisDep) -> Any:
    """Generate GitHub OAuth URL and store secure state parameter in Redis."""
    if not settings.GITHUB_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GitHub OAuth is not configured on the server",
        )

    state = secrets.token_urlsafe(32)
    # Store state in Redis for 10 minutes (600s)
    await redis.set(f"gitsprint:oauth_state:{state}", "pending", ex=600)

    auth_url = (
        f"https://github.com/login/oauth/authorize"
        f"?client_id={settings.GITHUB_CLIENT_ID}"
        f"&redirect_uri={settings.GITHUB_REDIRECT_URI}"
        f"&scope=repo,read:user,user:email"
        f"&state={state}"
    )
    return GitHubAuthUrl(authorization_url=auth_url, state=state)


@router.get("/github/callback", response_model=Token)
async def github_callback(
    session: SessionDep,
    redis: RedisDep,
    code: str = Query(...),
    state: str = Query(...),
) -> Any:
    """Handle GitHub OAuth callback, exchange code, upsert user, and persist encrypted token."""
    # Verify and invalidate OAuth state parameter
    state_key = f"gitsprint:oauth_state:{state}"
    stored_state = await redis.get(state_key)
    if not stored_state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OAuth state parameter",
        )
    await redis.delete(state_key)

    async with httpx.AsyncClient() as client:
        # 1. Exchange code for GitHub access token
        token_response = await client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.GITHUB_CLIENT_ID,
                "client_secret": settings.GITHUB_CLIENT_SECRET,
                "code": code,
                "redirect_uri": settings.GITHUB_REDIRECT_URI,
            },
        )
        token_data = token_response.json()
        github_token = token_data.get("access_token")
        if not github_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=token_data.get(
                    "error_description", "Failed to retrieve access token from GitHub"
                ),
            )

        # 2. Fetch user profile from GitHub
        user_response = await client.get(
            "https://api.github.com/user",
            headers={
                "Authorization": f"Bearer {github_token}",
                "Accept": "application/vnd.github.v3+json",
            },
        )
        if user_response.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to retrieve user profile from GitHub",
            )
        gh_user = user_response.json()

        # 3. Fetch primary email from GitHub if not public
        email = gh_user.get("email")
        if not email:
            emails_response = await client.get(
                "https://api.github.com/user/emails",
                headers={
                    "Authorization": f"Bearer {github_token}",
                    "Accept": "application/vnd.github.v3+json",
                },
            )
            if emails_response.status_code == 200:
                for email_record in emails_response.json():
                    if email_record.get("primary") and email_record.get("verified"):
                        email = email_record.get("email")
                        break

    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to obtain verified email address from GitHub account",
        )

    # 4. Upsert User in PostgreSQL
    user = session.exec(select(User).where(User.github_id == gh_user["id"])).first()
    if not user:
        user = session.exec(select(User).where(User.email == email)).first()

    encrypted_gh_token = encrypt_token(github_token)

    if user:
        user.github_id = gh_user["id"]
        user.github_username = gh_user.get("login")
        user.avatar_url = gh_user.get("avatar_url")
        user.github_access_token_encrypted = encrypted_gh_token
        if not user.full_name and gh_user.get("name"):
            user.full_name = gh_user.get("name")
    else:
        user = User(
            email=email,
            full_name=gh_user.get("name") or gh_user.get("login"),
            github_username=gh_user.get("login"),
            avatar_url=gh_user.get("avatar_url"),
            github_id=gh_user["id"],
            github_access_token_encrypted=encrypted_gh_token,
            is_active=True,
        )

    session.add(user)
    session.commit()
    session.refresh(user)

    # 5. Issue GitSprint JWT Access Token
    access_token = create_access_token(subject=user.id)
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserPublic.model_validate(user),
    )


@router.post("/refresh-token", response_model=Token)
def refresh_token(current_user: CurrentUserDep) -> Any:
    """Issue a fresh JWT access token for currently authenticated user."""
    access_token = create_access_token(subject=current_user.id)
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserPublic.model_validate(current_user),
    )
