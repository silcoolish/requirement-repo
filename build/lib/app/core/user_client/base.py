"""
外部用户服务适配层抽象基类（预留扩展）
当前本系统不对接外部用户管理接口，仅从 JWT 获取用户信息
未来对接时只需实现该接口并替换依赖注入
"""
from abc import ABC, abstractmethod
from typing import Optional


class UserClient(ABC):
    """外部用户管理服务适配器接口（预留）"""

    @abstractmethod
    async def get_user_info(self, user_id: str) -> Optional[dict]:
        """
        查询用户详细信息
        :param user_id: 外部用户服务的用户 ID
        :return: 用户信息字典，不存在返回 None
        预留字段示例：
        {
            "user_id": "xxx",
            "username": "张三",
            "department": "研发部",
            "permission": "secret",
            "is_admin": false,
        }
        """

    @abstractmethod
    async def batch_get_user_info(self, user_ids: list[str]) -> dict[str, dict]:
        """
        批量查询用户信息
        :param user_ids: 用户 ID 列表
        :return: {user_id: user_info} 字典
        """
