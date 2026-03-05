"""
屏蔽词/敏感词服务单元测试
"""
import pytest
from unittest.mock import AsyncMock, MagicMock

from app.services.word_service import WordService
from app.models.word import BlockedWord, SensitiveWord


class TestWordService:
    """词库服务测试"""

    @pytest.fixture
    def mock_repo(self):
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_repo):
        return WordService(mock_repo)

    @pytest.mark.asyncio
    async def test_get_active_blocked_words_cache(self, service, mock_repo):
        """屏蔽词缓存测试"""
        word = MagicMock(spec=BlockedWord)
        word.word = "test"
        word.replacement = "***"
        mock_repo.get_all_blocked_words.return_value = [word]

        # 两次调用
        await service.get_active_blocked_words()
        await service.get_active_blocked_words()

        # 只查询数据库一次（缓存命中）
        assert mock_repo.get_all_blocked_words.call_count == 1

    @pytest.mark.asyncio
    async def test_cache_invalidated_after_create(self, service, mock_repo):
        """创建后缓存应失效"""
        word = MagicMock(spec=BlockedWord)
        word.word = "test"
        word.replacement = "***"
        mock_repo.get_all_blocked_words.return_value = [word]
        mock_repo.create_blocked_word.return_value = word

        await service.get_active_blocked_words()
        await service.create_blocked_word("new_word")
        await service.get_active_blocked_words()

        # 缓存失效后应再次查询数据库
        assert mock_repo.get_all_blocked_words.call_count == 2

    @pytest.mark.asyncio
    async def test_import_blocked_words(self, service, mock_repo):
        """批量导入屏蔽词"""
        mock_repo.bulk_create_blocked_words.return_value = 3
        count = await service.import_blocked_words(["word1", "word2", "word3"])
        assert count == 3
        mock_repo.bulk_create_blocked_words.assert_called_once_with(["word1", "word2", "word3"])
