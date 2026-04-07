"""
用户管理路由

获取/更新当前用户信息。
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserUpdateRequest, UserInfo

router = APIRouter()


@router.get("/me")
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
):
    """获取当前用户信息"""
    return {
        "code": 200,
        "message": "success",
        "data": UserInfo.model_validate(current_user).model_dump(),
    }


@router.put("/me")
async def update_current_user_info(
    req: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """更新用户信息"""
    update_data = req.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(current_user, key, value)

    await db.flush()
    await db.refresh(current_user)

    return {
        "code": 200,
        "message": "更新成功",
        "data": UserInfo.model_validate(current_user).model_dump(),
    }
