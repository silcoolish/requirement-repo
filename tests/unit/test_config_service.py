"""
配置服务单元测试
"""
import pytest
from unittest.mock import AsyncMock, MagicMock

from app.services.config_service import ConfigService
from app.models.config import SystemConfig


class TestConfigService:
    """配置服务测试"""

    @pytest.fixture
    def mock_repo(self):
        repo = AsyncMock()
        return repo

    @pytest.fixture
    def service(self, mock_repo):
        return ConfigService(mock_repo)

    @pytest.mark.asyncio
    async def test_get_returns_default_when_not_found(self, service, mock_repo):
        """键不存在时返回默认值"""
        mock_repo.get_by_key.return_value = None
        result = await service.get("nonexistent.key", default="fallback")
        assert result == "fallback"

    @pytest.mark.asyncio
    async def test_get_deserializes_bool(self, service, mock_repo):
        """正确反序列化布尔值"""
        cfg = MagicMock(spec=SystemConfig)
        cfg.config_key = "retrieval.rerank.enabled"
        cfg.config_value = "true"
        cfg.value_type = "bool"
        mock_repo.get_by_key.return_value = cfg

        result = await service.get("retrieval.rerank.enabled")
        assert result is True

    @pytest.mark.asyncio
    async def test_get_deserializes_int(self, service, mock_repo):
        """正确反序列化整数值"""
        cfg = MagicMock(spec=SystemConfig)
        cfg.config_key = "retrieval.top_k"
        cfg.config_value = "20"
        cfg.value_type = "int"
        mock_repo.get_by_key.return_value = cfg

        result = await service.get("retrieval.top_k")
        assert result == 20

    @pytest.mark.asyncio
    async def test_get_uses_cache(self, service, mock_repo):
        """缓存命中时不重复查询数据库"""
        cfg = MagicMock(spec=SystemConfig)
        cfg.config_key = "test.key"
        cfg.config_value = '"cached"'
        cfg.value_type = "string"
        mock_repo.get_by_key.return_value = cfg

        # 第一次查询
        await service.get("test.key")
        # 第二次查询（应命中缓存）
        await service.get("test.key")

        # 数据库只被查询一次
        assert mock_repo.get_by_key.call_count == 1

    @pytest.mark.asyncio
    async def test_set_invalidates_cache(self, service, mock_repo):
        """写入后缓存被失效"""
        cfg = MagicMock(spec=SystemConfig)
        cfg.config_key = "test.key"
        cfg.config_value = '"value1"'
        cfg.value_type = "string"
        mock_repo.get_by_key.return_value = cfg

        # 第一次查询（建立缓存）
        await service.get("test.key")
        # 写入（失效缓存）
        await service.set("test.key", "value2")
        # 再次查询（应再次查数据库）
        await service.get("test.key")

        # 数据库被查询了两次（第三次才应该是第二次DB查询）
        assert mock_repo.get_by_key.call_count >= 2
