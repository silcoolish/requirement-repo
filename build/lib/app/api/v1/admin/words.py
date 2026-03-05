"""
屏蔽词和敏感词管理 API 路由（管理员）
"""
import structlog
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.core.database.session import get_db
from app.dependencies import require_admin
from app.repositories.word_repo import WordRepository
from app.repositories.operation_log_repo import OperationLogRepository
from app.schemas.common import ApiResponse
from app.schemas.current_user import CurrentUser
from app.schemas.word import (
    BlockedWordCreate,
    BlockedWordResponse,
    SensitiveWordCreate,
    SensitiveWordResponse,
    WordImportRequest,
)
from app.services.word_service import WordService

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/words", tags=["词库管理"])


def _make_word_service(session: AsyncSession) -> WordService:
    return WordService(WordRepository(session))


# ================================================================
# 屏蔽词接口
# ================================================================

@router.get(
    "/blocked",
    response_model=ApiResponse[list[BlockedWordResponse]],
    summary="获取屏蔽词列表",
)
async def list_blocked_words(
    admin: CurrentUser = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    words = await _make_word_service(session).list_blocked_words()
    return ApiResponse.ok([BlockedWordResponse.model_validate(w) for w in words])


@router.post(
    "/blocked",
    response_model=ApiResponse[BlockedWordResponse],
    summary="添加屏蔽词",
)
async def create_blocked_word(
    body: BlockedWordCreate,
    admin: CurrentUser = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    word = await _make_word_service(session).create_blocked_word(
        body.word, body.replacement, body.is_active
    )
    return ApiResponse.ok(BlockedWordResponse.model_validate(word))


@router.delete(
    "/blocked/{word_id}",
    response_model=ApiResponse[None],
    summary="删除屏蔽词",
)
async def delete_blocked_word(
    word_id: int,
    admin: CurrentUser = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    success = await _make_word_service(session).delete_blocked_word(word_id)
    if not success:
        raise HTTPException(status_code=404, detail="屏蔽词不存在")
    return ApiResponse.ok(None)


@router.post(
    "/blocked/import",
    response_model=ApiResponse[dict],
    summary="批量导入屏蔽词",
)
async def import_blocked_words(
    body: WordImportRequest,
    admin: CurrentUser = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    count = await _make_word_service(session).import_blocked_words(body.words)
    return ApiResponse.ok({"imported": count})


# ================================================================
# 敏感词接口
# ================================================================

@router.get(
    "/sensitive",
    response_model=ApiResponse[list[SensitiveWordResponse]],
    summary="获取敏感词列表",
)
async def list_sensitive_words(
    admin: CurrentUser = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    words = await _make_word_service(session).list_sensitive_words()
    return ApiResponse.ok([SensitiveWordResponse.model_validate(w) for w in words])


@router.post(
    "/sensitive",
    response_model=ApiResponse[SensitiveWordResponse],
    summary="添加敏感词",
)
async def create_sensitive_word(
    body: SensitiveWordCreate,
    admin: CurrentUser = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    word = await _make_word_service(session).create_sensitive_word(
        body.word, body.hint, body.is_active
    )
    return ApiResponse.ok(SensitiveWordResponse.model_validate(word))


@router.delete(
    "/sensitive/{word_id}",
    response_model=ApiResponse[None],
    summary="删除敏感词",
)
async def delete_sensitive_word(
    word_id: int,
    admin: CurrentUser = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    success = await _make_word_service(session).delete_sensitive_word(word_id)
    if not success:
        raise HTTPException(status_code=404, detail="敏感词不存在")
    return ApiResponse.ok(None)


@router.post(
    "/sensitive/import",
    response_model=ApiResponse[dict],
    summary="批量导入敏感词",
)
async def import_sensitive_words(
    body: WordImportRequest,
    admin: CurrentUser = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    count = await _make_word_service(session).import_sensitive_words(body.words)
    return ApiResponse.ok({"imported": count})
