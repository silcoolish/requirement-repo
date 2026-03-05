"""
后台配置管理 API 路由
提供系统配置的查询和更新接口（需管理员权限）
"""
import structlog
from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.core.database.session import get_db
from app.dependencies import require_admin
from app.repositories.config_repo import ConfigRepository
from app.schemas.common import ApiResponse
from app.schemas.config import ConfigBatchUpdateRequest, ConfigItem, ConfigUpdateRequest
from app.schemas.current_user import CurrentUser
from app.services.config_service import ConfigService

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/config", tags=["后台配置"])


def _make_config_service(session: AsyncSession) -> ConfigService:
    return ConfigService(ConfigRepository(session))


@router.get(
    "",
    response_model=ApiResponse[list[ConfigItem]],
    summary="获取配置列表",
)
async def list_configs(
    category: Optional[str] = Query(default=None, description="配置分类过滤"),
    admin: CurrentUser = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """获取所有系统配置（管理员）"""
    config_repo = ConfigRepository(session)
    configs = await config_repo.get_all(category=category)
    result = []
    for cfg in configs:
        # 敏感配置不返回值
        item = ConfigItem(
            id=cfg.id,
            config_key=cfg.config_key,
            config_value=None if cfg.is_sensitive else cfg.config_value,
            value_type=cfg.value_type,
            description=cfg.description,
            category=cfg.category,
            is_sensitive=cfg.is_sensitive,
        )
        result.append(item)
    return ApiResponse.ok(result)


@router.put(
    "/{key}",
    response_model=ApiResponse[ConfigItem],
    summary="更新单条配置",
)
async def update_config(
    key: str = Path(..., description="配置键（如 retrieval.rerank.enabled）"),
    body: ConfigUpdateRequest = ...,
    admin: CurrentUser = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """更新单条配置项"""
    config_service = _make_config_service(session)
    await config_service.set(key, body.config_value, body.description)

    # 返回更新后的配置
    config_repo = ConfigRepository(session)
    cfg = await config_repo.get_by_key(key)
    if not cfg:
        return ApiResponse.fail("配置不存在")

    return ApiResponse.ok(
        ConfigItem(
            id=cfg.id,
            config_key=cfg.config_key,
            config_value=cfg.config_value,
            value_type=cfg.value_type,
            description=cfg.description,
            category=cfg.category,
            is_sensitive=cfg.is_sensitive,
        )
    )


@router.post(
    "/batch",
    response_model=ApiResponse[None],
    summary="批量更新配置",
)
async def batch_update_config(
    body: ConfigBatchUpdateRequest,
    admin: CurrentUser = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """批量更新配置项"""
    config_service = _make_config_service(session)
    await config_service.batch_set(body.configs)
    logger.info("Batch config updated", count=len(body.configs), user_id=admin.user_id)
    return ApiResponse.ok(None)
