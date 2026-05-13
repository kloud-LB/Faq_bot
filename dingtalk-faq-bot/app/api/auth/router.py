from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_jwt_token
from app.services.dingtalk_service import get_user_info_by_code
from app.models.models import DingTalkUser

router = APIRouter(prefix="/api/auth", tags=["Auth"])


class AuthCodeRequest(BaseModel):
    auth_code: str


class DevLoginRequest(BaseModel):
    username: str = "dev_admin"


class TokenResponse(BaseModel):
    token: str
    user_id: str
    name: str
    role: str
    managed_category_ids: list[int]


@router.post("/dingtalk-login", response_model=TokenResponse)
def dingtalk_login(req: AuthCodeRequest, db: Session = Depends(get_db)):
    """
    Exchange DingTalk auth_code for user info and JWT token.
    Used by the H5 backend for 免登.
    """
    try:
        user_info = get_user_info_by_code(req.auth_code)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"免登失败: {str(e)}")

    user_id = user_info.get("userid", "")
    name = user_info.get("name", "")
    avatar = user_info.get("avatar", "")

    if not user_id:
        raise HTTPException(status_code=400, detail="无法获取钉钉用户信息")

    # Find or create user
    user = db.query(DingTalkUser).filter(
        DingTalkUser.dingtalk_user_id == user_id
    ).first()

    if not user:
        user = DingTalkUser(
            dingtalk_user_id=user_id,
            name=name,
            avatar=avatar,
            role="category_manager",  # Default role — admin must be set manually
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        if name:
            user.name = name
        if avatar:
            user.avatar = avatar
        db.commit()

    token = create_jwt_token(user_id, user.role)
    return TokenResponse(
        token=token,
        user_id=user.dingtalk_user_id,
        name=user.name,
        role=user.role,
        managed_category_ids=user.get_managed_category_ids(),
    )


@router.post("/dev-login", response_model=TokenResponse)
def dev_login(req: DevLoginRequest = DevLoginRequest(), db: Session = Depends(get_db)):
    """
    Dev-only login: get JWT token without DingTalk auth.
    Only works when APP_DEBUG=true.
    """
    settings = get_settings()
    if not settings.app_debug:
        raise HTTPException(status_code=403, detail="Dev login disabled in production")
    user = db.query(DingTalkUser).filter(
        DingTalkUser.dingtalk_user_id == req.username
    ).first()
    if not user:
        raise HTTPException(status_code=404, detail="Dev user not found")
    token = create_jwt_token(user.dingtalk_user_id, user.role)
    return TokenResponse(
        token=token,
        user_id=user.dingtalk_user_id,
        name=user.name,
        role=user.role,
        managed_category_ids=user.get_managed_category_ids(),
    )
