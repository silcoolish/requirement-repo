"""
配置服务
提供系统配置的读写，带 TTL=60s 的内存缓存
写入时立即失效缓存，保证一致性
"""
import json
import time
from typing import Any, Optional

import structlog

from app.repositories.config_repo import ConfigRepository

logger = structlog.get_logger(__name__)

# 缓存 TTL（秒）
CACHE_TTL = 60


class ConfigService:
    """
    系统配置服务
    维护内存缓存减少数据库查询，写操作立即失效缓存
    """

    def __init__(self, config_repo: ConfigRepository) -> None:
        self._repo = config_repo
        # 缓存结构：{key: (value, expire_time)}
        self._cache: dict[str, tuple[Any, float]] = {}
        # 全量缓存：存储所有配置的快照（expire_time）
        self._all_cache_expire: float = 0

    async def get(self, key: str, default: Any = None) -> Any:
        """
        读取配置值（优先从缓存）
        :param key: 配置键
        :param default: 默认值（键不存在时返回）
        :return: 反序列化后的配置值
        """
        now = time.monotonic()

        # 命中缓存
        if key in self._cache:
            value, expire_at = self._cache[key]
            if now < expire_at:
                return value
            del self._cache[key]

        # 从数据库读取
        config = await self._repo.get_by_key(key)
        if config is None:
            return default

        value = self._deserialize(config.config_value, config.value_type)
        self._cache[key] = (value, now + CACHE_TTL)
        return value

    async def get_all_as_dict(self, category: Optional[str] = None) -> dict[str, Any]:
        """获取所有配置的字典（用于批量读取，如构建 RAG 图时）"""
        configs = await self._repo.get_all(category=category)
        return {
            cfg.config_key: self._deserialize(cfg.config_value, cfg.value_type)
            for cfg in configs
        }

    async def set(self, key: str, value: Any, description: Optional[str] = None) -> None:
        """
        写入配置值，立即失效相关缓存
        :param key: 配置键
        :param value: 配置值
        :param description: 配置描述
        """
        await self._repo.set_value(key, value, description)
        # 立即失效该键的缓存
        self._cache.pop(key, None)
        # 失效全量缓存
        self._all_cache_expire = 0
        logger.info("Config updated and cache invalidated", key=key)

    async def batch_set(self, configs: dict[str, Any]) -> None:
        """批量更新配置"""
        await self._repo.batch_update(configs)
        # 批量失效缓存
        for key in configs:
            self._cache.pop(key, None)
        self._all_cache_expire = 0
        logger.info("Batch config updated", count=len(configs))

    def _deserialize(self, raw: Optional[str], value_type: str) -> Any:
        """将 JSON 字符串反序列化为 Python 对象"""
        if raw is None:
            return None
        try:
            parsed = json.loads(raw)
            # 类型强制转换
            if value_type == "bool":
                return bool(parsed)
            elif value_type == "int":
                return int(parsed)
            elif value_type == "float":
                return float(parsed)
            return parsed
        except (json.JSONDecodeError, ValueError):
            return raw
