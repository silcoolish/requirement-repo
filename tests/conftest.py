"""
测试配置和公共 fixtures
"""
import pytest
from httpx import AsyncClient

from app.main import app
from app.schemas.current_user import CurrentUser


@pytest.fixture
def mock_admin_user() -> CurrentUser:
    """模拟管理员用户"""
    return CurrentUser(
        user_id="admin-001",
        username="admin",
        permission="confidential",
        is_admin=True,
    )


@pytest.fixture
def mock_normal_user() -> CurrentUser:
    """模拟普通用户"""
    return CurrentUser(
        user_id="user-001",
        username="user",
        permission="unclassified",
        is_admin=False,
    )


@pytest.fixture
async def client() -> AsyncClient:
    """FastAPI 测试客户端"""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
