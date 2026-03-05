"""
系统配置仓库层
封装系统配置 KV 的数据库操作
"""
import json
from typing import Any, Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.config import SystemConfig


class ConfigRepository:
    """系统配置仓库"""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_key(self, key: str) -> Optional[SystemConfig]:
        """按键查询配置"""
        result = await self._session.execute(
            select(SystemConfig).where(SystemConfig.config_key == key)
        )
        return result.scalar_one_or_none()

    async def get_all(
        self, category: Optional[str] = None
    ) -> list[SystemConfig]:
        """查询所有配置（可按分类过滤）"""
        query = select(SystemConfig)
        if category:
            query = query.where(SystemConfig.category == category)
        query = query.order_by(SystemConfig.category, SystemConfig.config_key)
        result = await self._session.execute(query)
        return list(result.scalars().all())

    async def set_value(self, key: str, value: Any, description: Optional[str] = None) -> SystemConfig:
        """设置配置值（不存在则创建）"""
        config = await self.get_by_key(key)
        serialized = self._serialize(value)
        value_type = self._detect_type(value)

        if config:
            # 更新现有配置
            update_values: dict = {
                "config_value": serialized,
                "value_type": value_type,
            }
            if description is not None:
                update_values["description"] = description
            await self._session.execute(
                update(SystemConfig)
                .where(SystemConfig.config_key == key)
                .values(**update_values)
            )
            await self._session.refresh(config)
            return config
        else:
            # 创建新配置
            new_config = SystemConfig(
                config_key=key,
                config_value=serialized,
                value_type=value_type,
                description=description,
            )
            self._session.add(new_config)
            await self._session.flush()
            return new_config

    async def batch_update(self, configs: dict[str, Any]) -> list[SystemConfig]:
        """批量更新配置"""
        results = []
        for key, value in configs.items():
            config = await self.set_value(key, value)
            results.append(config)
        return results

    def _serialize(self, value: Any) -> str:
        """将值序列化为 JSON 字符串"""
        return json.dumps(value, ensure_ascii=False)

    def _detect_type(self, value: Any) -> str:
        """推断值类型"""
        if isinstance(value, bool):
            return "bool"
        elif isinstance(value, int):
            return "int"
        elif isinstance(value, float):
            return "float"
        elif isinstance(value, str):
            return "string"
        else:
            return "json"
