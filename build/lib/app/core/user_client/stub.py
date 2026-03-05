"""
外部用户服务桩实现
当前不对接外部用户服务，仅返回 JWT 中已有的信息
当需要真实对接时，实现 UserClient 接口并在依赖注入中替换本类
"""
from typing import Optional

from app.core.user_client.base import UserClient
from app.schemas.current_user import CurrentUser


class StubUserClient(UserClient):
    """
    用户服务桩实现
    仅从 JWT claims 提取信息，无网络调用
    适用于外部用户服务尚未对接时的本地开发和测试
    """

    async def get_user_info(self, user_id: str) -> Optional[dict]:
        """
        桩实现：直接返回基本信息
        真实实现应向外部用户服务发起 HTTP 请求
        """
        return {
            "user_id": user_id,
            "username": None,  # JWT 中无用户名时为 None
        }

    async def batch_get_user_info(self, user_ids: list[str]) -> dict[str, dict]:
        """
        桩实现：批量返回基本信息
        """
        return {
            uid: {"user_id": uid, "username": None}
            for uid in user_ids
        }
