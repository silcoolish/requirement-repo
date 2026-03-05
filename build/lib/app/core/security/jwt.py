"""
JWT 验证工具
验证外部用户管理服务签发的 Token，从 claims 中提取用户信息
"""
from typing import Optional

import structlog
from jose import JWTError, jwt

from app.config.settings import get_settings
from app.schemas.current_user import CurrentUser

logger = structlog.get_logger(__name__)
settings = get_settings()


class JWTVerifier:
    """JWT 验证器，支持 HMAC 和 RSA 签名算法"""

    def __init__(self) -> None:
        # 优先使用公钥（RSA/EC），不存在时使用共享密钥（HMAC）
        self._secret = settings.auth_jwt_public_key or settings.auth_jwt_secret
        self._algorithm = settings.auth_jwt_algorithm
        self._issuer = settings.auth_jwt_issuer

    def decode(self, token: str) -> Optional[CurrentUser]:
        """
        解码并验证 JWT Token
        :param token: JWT 字符串（不含 Bearer 前缀）
        :return: CurrentUser 对象，验证失败返回 None
        """
        try:
            options = {}
            decode_kwargs: dict = {
                "algorithms": [self._algorithm],
                "options": options,
            }

            # 可选：验证 issuer
            if self._issuer:
                decode_kwargs["issuer"] = self._issuer

            payload = jwt.decode(
                token,
                self._secret,
                **decode_kwargs,
            )

            user_id = payload.get("sub") or payload.get("user_id")
            if not user_id:
                logger.warning("JWT missing user_id/sub claim")
                return None

            permission = payload.get("permission", "unclassified")
            username = payload.get("username") or payload.get("name")
            is_admin = payload.get("is_admin", False)

            # 保存完整 claims 到 extra_claims 供后续扩展
            standard_fields = {"sub", "user_id", "permission", "username", "name", "is_admin", "iat", "exp", "iss"}
            extra_claims = {k: v for k, v in payload.items() if k not in standard_fields}

            return CurrentUser(
                user_id=str(user_id),
                permission=permission,
                username=username,
                is_admin=bool(is_admin),
                extra_claims=extra_claims or None,
            )

        except JWTError as e:
            logger.warning("JWT verification failed", error=str(e))
            return None


# 模块级单例
_verifier: Optional[JWTVerifier] = None


def get_jwt_verifier() -> JWTVerifier:
    """获取 JWT 验证器单例"""
    global _verifier
    if _verifier is None:
        _verifier = JWTVerifier()
    return _verifier
