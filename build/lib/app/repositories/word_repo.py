"""
屏蔽词和敏感词仓库层
"""
from typing import Optional

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.word import BlockedWord, SensitiveWord


class WordRepository:
    """屏蔽词仓库"""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ---- 屏蔽词 ----

    async def get_all_blocked_words(self, active_only: bool = False) -> list[BlockedWord]:
        """获取所有屏蔽词"""
        query = select(BlockedWord)
        if active_only:
            query = query.where(BlockedWord.is_active == True)
        result = await self._session.execute(query)
        return list(result.scalars().all())

    async def get_blocked_word_by_id(self, word_id: int) -> Optional[BlockedWord]:
        """按 ID 查询屏蔽词"""
        result = await self._session.execute(
            select(BlockedWord).where(BlockedWord.id == word_id)
        )
        return result.scalar_one_or_none()

    async def create_blocked_word(self, word: str, replacement: str = "***", is_active: bool = True) -> BlockedWord:
        """创建屏蔽词"""
        blocked = BlockedWord(word=word, replacement=replacement, is_active=is_active)
        self._session.add(blocked)
        await self._session.flush()
        return blocked

    async def delete_blocked_word(self, word_id: int) -> bool:
        """删除屏蔽词"""
        result = await self._session.execute(
            delete(BlockedWord).where(BlockedWord.id == word_id)
        )
        return result.rowcount > 0

    async def bulk_create_blocked_words(self, words: list[str]) -> int:
        """批量创建屏蔽词，返回创建数量"""
        count = 0
        for word in words:
            # 跳过已存在的词
            exists = await self._session.execute(
                select(BlockedWord).where(BlockedWord.word == word)
            )
            if not exists.scalar_one_or_none():
                self._session.add(BlockedWord(word=word))
                count += 1
        await self._session.flush()
        return count

    # ---- 敏感词 ----

    async def get_all_sensitive_words(self, active_only: bool = False) -> list[SensitiveWord]:
        """获取所有敏感词"""
        query = select(SensitiveWord)
        if active_only:
            query = query.where(SensitiveWord.is_active == True)
        result = await self._session.execute(query)
        return list(result.scalars().all())

    async def get_sensitive_word_by_id(self, word_id: int) -> Optional[SensitiveWord]:
        """按 ID 查询敏感词"""
        result = await self._session.execute(
            select(SensitiveWord).where(SensitiveWord.id == word_id)
        )
        return result.scalar_one_or_none()

    async def create_sensitive_word(
        self, word: str, hint: Optional[str] = None, is_active: bool = True
    ) -> SensitiveWord:
        """创建敏感词"""
        sensitive = SensitiveWord(word=word, hint=hint, is_active=is_active)
        self._session.add(sensitive)
        await self._session.flush()
        return sensitive

    async def delete_sensitive_word(self, word_id: int) -> bool:
        """删除敏感词"""
        result = await self._session.execute(
            delete(SensitiveWord).where(SensitiveWord.id == word_id)
        )
        return result.rowcount > 0

    async def bulk_create_sensitive_words(self, words: list[str]) -> int:
        """批量创建敏感词，返回创建数量"""
        count = 0
        for word in words:
            exists = await self._session.execute(
                select(SensitiveWord).where(SensitiveWord.word == word)
            )
            if not exists.scalar_one_or_none():
                self._session.add(SensitiveWord(word=word))
                count += 1
        await self._session.flush()
        return count
