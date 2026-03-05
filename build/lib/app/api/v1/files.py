"""
文件管理 API 路由
提供文件上传、下载、列表、删除和重解析接口
"""
from typing import Optional

import structlog
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.constants import Classification, FileFormat, FileStatus
from app.core.database.session import get_db
from app.core.storage.minio_storage import MinioStorage
from app.core.vector_store.milvus_store import MilvusStore
from app.dependencies import require_auth
from app.repositories.config_repo import ConfigRepository
from app.repositories.file_repo import FileRepository
from app.repositories.operation_log_repo import OperationLogRepository
from app.schemas.common import ApiResponse, PaginationMeta
from app.schemas.current_user import CurrentUser
from app.schemas.file import FileDetail, FileListRequest, FileUploadResponse
from app.services.config_service import ConfigService
from app.services.file_service import FileService
from app.utils.pagination import make_pagination
from app.worker.task_queue import ParseTask, get_task_queue

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/files", tags=["文件管理"])


def _make_file_service(session: AsyncSession) -> FileService:
    """创建文件服务实例"""
    return FileService(
        file_repo=FileRepository(session),
        storage=MinioStorage(),
        vector_store=MilvusStore(),
        config_service=ConfigService(ConfigRepository(session)),
    )


@router.post(
    "/upload",
    response_model=ApiResponse[FileUploadResponse],
    status_code=status.HTTP_201_CREATED,
    summary="上传文件",
    description="上传需求文档，立即返回，系统异步解析文档并入向量库",
)
async def upload_file(
    file: UploadFile = File(..., description="文件（支持 pdf/docx/doc/md）"),
    classification: Classification = Form(
        default=Classification.UNCLASSIFIED,
        description="文件密级（unclassified/secret/confidential）",
    ),
    current_user: CurrentUser = Depends(require_auth),
    session: AsyncSession = Depends(get_db),
):
    """上传文件接口"""
    if not file.filename:
        raise ValueError("文件名不能为空")

    # 提取文件格式
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in [f.value for f in FileFormat]:
        raise ValueError(f"不支持的文件格式：{ext}")

    data = await file.read()
    file_service = _make_file_service(session)

    file_record = await file_service.upload_file(
        filename=file.filename,
        data=data,
        file_format=ext,
        classification=classification.value,
        current_user=current_user,
    )

    # 将解析任务加入异步队列
    task = ParseTask(
        file_id=file_record.id,
        storage_path=file_record.storage_path,
        file_format=file_record.file_format,
        classification=file_record.classification,
        filename=file_record.filename,
    )
    queue = get_task_queue()
    await queue.put(task)

    logger.info(
        "File uploaded, parse task queued",
        file_id=file_record.id,
        user_id=current_user.user_id,
    )

    # 记录操作日志
    log_repo = OperationLogRepository(session)
    await log_repo.create(
        user_id=current_user.user_id,
        action="upload_file",
        resource_type="file",
        resource_id=file_record.id,
        response_status=201,
    )

    return ApiResponse.ok(FileUploadResponse.model_validate(file_record))


@router.get(
    "",
    response_model=ApiResponse[list[FileDetail]],
    summary="文件列表",
)
async def list_files(
    page: int = Query(default=1, ge=1, description="页码"),
    limit: int = Query(default=20, ge=1, le=100, description="每页数量"),
    status_filter: Optional[FileStatus] = Query(default=None, alias="status"),
    classification: Optional[Classification] = Query(default=None),
    file_format: Optional[FileFormat] = Query(default=None),
    filename: Optional[str] = Query(default=None, description="文件名模糊搜索"),
    current_user: CurrentUser = Depends(require_auth),
    session: AsyncSession = Depends(get_db),
):
    """获取文件列表"""
    file_service = _make_file_service(session)
    files, total = await file_service.list_files(
        page=page,
        limit=limit,
        status=status_filter.value if status_filter else None,
        classification=classification.value if classification else None,
        file_format=file_format.value if file_format else None,
        filename=filename,
    )
    return ApiResponse.ok(
        data=[FileDetail.model_validate(f) for f in files],
        meta=make_pagination(total, page, limit),
    )


@router.get(
    "/{file_id}",
    response_model=ApiResponse[FileDetail],
    summary="文件详情",
)
async def get_file(
    file_id: str,
    current_user: CurrentUser = Depends(require_auth),
    session: AsyncSession = Depends(get_db),
):
    """获取文件详情"""
    file_service = _make_file_service(session)
    file = await file_service.get_file(file_id)
    if not file:
        raise HTTPException(status_code=404, detail="文件不存在")
    return ApiResponse.ok(FileDetail.model_validate(file))


@router.get(
    "/{file_id}/download",
    summary="文件下载",
    description="302 重定向到 MinIO 预签名下载 URL",
)
async def download_file(
    file_id: str,
    current_user: CurrentUser = Depends(require_auth),
    session: AsyncSession = Depends(get_db),
):
    """文件下载（重定向到 MinIO 预签名 URL）"""
    file_service = _make_file_service(session)
    url = await file_service.get_download_url(file_id)
    if not url:
        raise HTTPException(status_code=404, detail="文件不存在")
    return RedirectResponse(url=url, status_code=302)


@router.delete(
    "/{file_id}",
    response_model=ApiResponse[None],
    summary="删除文件",
)
async def delete_file(
    file_id: str,
    current_user: CurrentUser = Depends(require_auth),
    session: AsyncSession = Depends(get_db),
):
    """删除文件（同时删除 MinIO 存储和 Milvus 向量数据）"""
    file_service = _make_file_service(session)
    success = await file_service.delete_file(file_id)
    if not success:
        raise HTTPException(status_code=404, detail="文件不存在")

    log_repo = OperationLogRepository(session)
    await log_repo.create(
        user_id=current_user.user_id,
        action="delete_file",
        resource_type="file",
        resource_id=file_id,
        response_status=200,
    )

    return ApiResponse.ok(None)


@router.post(
    "/{file_id}/reparse",
    response_model=ApiResponse[FileDetail],
    summary="重新解析",
    description="对解析失败的文件重新触发解析流程",
)
async def reparse_file(
    file_id: str,
    current_user: CurrentUser = Depends(require_auth),
    session: AsyncSession = Depends(get_db),
):
    """重解析接口：仅对 parse_failed 状态的文件有效"""
    file_service = _make_file_service(session)
    file = await file_service.prepare_reparse(file_id)
    if not file:
        raise HTTPException(
            status_code=400,
            detail="文件不存在或状态不是 parse_failed，无法重解析",
        )

    # 重新入队
    task = ParseTask(
        file_id=file.id,
        storage_path=file.storage_path,
        file_format=file.file_format,
        classification=file.classification,
        filename=file.filename,
    )
    queue = get_task_queue()
    await queue.put(task)

    logger.info("Reparse task queued", file_id=file_id)

    return ApiResponse.ok(FileDetail.model_validate(file))
