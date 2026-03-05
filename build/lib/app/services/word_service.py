"""
屏蔽词/敏感词服务
管理屏蔽词和敏感词的 CRUD 操作，带内存缓存
"""
import time
from typing import Optional

import structlog

from app.repositories.word_repo import WordRepository

logger = structlog.get_logger(__name__)

WORD_CACHE_TTL = 300  # 词库缓存 5 分钟


class WordService:
    """屏蔽词/敏感词服务"""

    def __init__(self, word_repo: WordRepository) -> None:
        self._repo = word_repo
        # 词库缓存
        self._blocked_cache: Optional[tuple[list[dict], float]] = None
        self._sensitive_cache: Optional[tuple[list[dict], float]] = None

    async def get_active_blocked_words(self) -> list[dict]:
        """获取启用的屏蔽词列表（带缓存）"""
        now = time.monotonic()
        if self._blocked_cache and now < self._blocked_cache[1]:
            return self._blocked_cache[0]

        words = await self._repo.get_all_blocked_words(active_only=True)
        result = [{"word": w.word, "replacement": w.replacement} for w in words]
        self._blocked_cache = (result, now + WORD_CACHE_TTL)
        return result

    async def get_active_sensitive_words(self) -> list[dict]:
        """获取启用的敏感词列表（带缓存）"""
        now = time.monotonic()
        if self._sensitive_cache and now < self._sensitive_cache[1]:
            return self._sensitive_cache[0]

        words = await self._repo.get_all_sensitive_words(active_only=True)
        result = [{"word": w.word, "hint": w.hint} for w in words]
        self._sensitive_cache = (result, now + WORD_CACHE_TTL)
        return result

    def invalidate_cache(self) -> None:
        """失效词库缓存（写操作后调用）"""
        self._blocked_cache = None
        self._sensitive_cache = None

    # ---- 屏蔽词管理 ----

    async def list_blocked_words(self) -> list:
        """获取全部屏蔽词"""
        return await self._repo.get_all_blocked_words()

    async def create_blocked_word(
        self, word: str, replacement: str = "***", is_active: bool = True
    ):
        """创建屏蔽词"""
        result = await self._repo.create_blocked_word(word, replacement, is_active)
        self.invalidate_cache()
        return result

    async def delete_blocked_word(self, word_id: int) -> bool:
        """删除屏蔽词"""
        success = await self._repo.delete_blocked_word(word_id)
        if success:
            self.invalidate_cache()
        return success

    async def import_blocked_words(self, words: list[str]) -> int:
        """批量导入屏蔽词"""
        count = await self._repo.bulk_create_blocked_words(words)
        self.invalidate_cache()
        return count

    # ---- 敏感词管理 ----

    async def list_sensitive_words(self) -> list:
        """获取全部敏感词"""
        return await self._repo.get_all_sensitive_words()

    async def create_sensitive_word(
        self, word: str, hint: Optional[str] = None, is_active: bool = True
    ):
        """创建敏感词"""
        result = await self._repo.create_sensitive_word(word, hint, is_active)
        self.invalidate_cache()
        return result

    async def delete_sensitive_word(self, word_id: int) -> bool:
        """删除敏感词"""
        success = await self._repo.delete_sensitive_word(word_id)
        if success:
            self.invalidate_cache()
        return success

    async def import_sensitive_words(self, words: list[str]) -> int:
        """批量导入敏感词"""
        count = await self._repo.bulk_create_sensitive_words(words)
        self.invalidate_cache()
        return count
