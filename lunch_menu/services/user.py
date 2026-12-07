from typing import Annotated, Any
from secrets import token_urlsafe
from hashlib import shake_256
from base64 import urlsafe_b64encode
from fastapi import Depends, HTTPException
from fastapi import status
from federatedidentity import Issuer, verify_id_token
from federatedidentity.exceptions import FederatedIdentityError
from lunch_menu.models.settings import Settings
from lunch_menu.services.logger import Logger
from lunch_menu.services.redis_client import RedisClient

async def discover_issuers(allowed_issuers: list[str]) -> dict[str, Issuer]:
    result = []

    for issuer_url in allowed_issuers:
        result.append(await Issuer.async_from_discovery(issuer_url))

    return result

def hash_user_id(iss: str, sub: str, *, digest_length: int = 30):
    digest = shake_256(f"{iss}:{sub}".encode()).digest(digest_length)
    return urlsafe_b64encode(digest).decode()

class UserService:
    user_profile_expiration = 2_628_000

    @classmethod
    async def initialize(self, settings: Settings, logger: Logger):
        self.issuers = await discover_issuers(settings.oauth2_clients.keys())
        self.valid_audiences = settings.oauth2_clients.values()
        self.session_expiration = settings.session_expiration

        logger.info(f"Discovered {len(self.issuers)} issuers: {str.join(", ", (issuser.name for issuser in self.issuers))}")

    def __init__(self, redis_client: Annotated[RedisClient, Depends(RedisClient)]):
        self.redis_client = redis_client

    async def create_session(self, id_token: str) -> str:
        try:
            claims = verify_id_token(id_token, valid_issuers = self.issuers, valid_audiences = self.valid_audiences)
        except FederatedIdentityError:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Failed to validate id token")

        user = {
            "name": claims["name"] if "name" in claims else "???",
            "picture": claims["picture"] if "picture" in claims else None
        }

        user_id = hash_user_id(claims["iss"], claims["sub"])
        token = token_urlsafe(30)

        await self.redis_client.set_and_hash_set(
            f"session:{token}", user_id, self.session_expiration,
            "users", user_id, user, self.user_profile_expiration
        )

        return token

    async def get_session(self, token: str) -> str:
        user_id = await self.redis_client.get(f"session:{token}", expiration = self.session_expiration)

        if user_id is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid session token")

        return user_id

    async def get_user(self, token: str) -> dict:
        user_id = await self.get_session(token)

        if user_id is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid session token")

        user = await self.redis_client.hash_get("users", user_id, expiration = self.user_profile_expiration)

        if user is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid user")

        return {"id": user_id, **user}

    async def delete_session(self, token: str):
        session_existed = await self.redis_client.delete(f"session:{token}") > 0

        if not session_existed:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid session token")

    async def get_user_settings(self, token: str) -> Any | None:
        user_id = await self.get_session(token)
        settings = await self.redis_client.get(f"settings:{user_id}")

        return settings

    async def set_user_settings(self, token: str, settings: Any):
        user_id = await self.get_session(token)
        await self.redis_client.set(f"settings:{user_id}", settings)

    async def delete_user_settings(self, token: str):
        user_id = await self.get_session(token)
        await self.redis_client.delete(f"settings:{user_id}")        