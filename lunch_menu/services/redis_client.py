import json
from datetime import datetime
from typing import Any
from redis.asyncio import Redis
from lunch_menu.models.settings import Settings
from lunch_menu.services.logger import Logger

serialize = lambda value: json.dumps(value, ensure_ascii = False)
deserialize = lambda value: json.loads(value)

class RedisClient:
    @classmethod
    async def initialize(self, settings: Settings, logger: Logger):
        self.client = Redis.from_url(settings.redis_url)
        
        try:
            await self.client.ping()
        except:
            raise ConnectionError(f"Failed to connect to redis, url: {settings.redis_url}")
        
        logger.info(f"Using redis: \"{settings.redis_url}\"")

    @classmethod
    async def close(self):
        await self.client.aclose()
        del self.client

    async def get(self, key: str, *, expiration: int | None = None) -> Any:
        if expiration is None:
            value = await self.client.get(key)
        else:
            value = await self.client.getex(key, ex = expiration)

        if value is not None:
            value = deserialize(value)

        return value

    async def set(self, key: str, value: Any, *, expiration: int | None = None):
        value = serialize(value)

        await self.client.set(key, value, ex = expiration)
    
    async def hash_get(self, key: str, field: str, *, expiration: int | None = None) -> Any | None:
        if expiration is None:
            value = await self.client.hget(key, field)
        else:
            value = await self.client.hgetex(key, field, ex = expiration)
            value = value[0]

        if value is not None:
            value = deserialize(value)

        return value

    async def hash_set(self, key: str, field: str, value: Any, *, expiration: int | None = None, absolute_expiration: datetime | None = None):
        if expiration is not None and absolute_expiration is not None:
            raise ValueError("Both expiration and absolute_expiration cannot be provided at the same time")

        value = serialize(value)

        if expiration is None and absolute_expiration is None:
            await self.client.hset(key, field, value)
        else:
            if expiration is not None:
                await self.client.hsetex(key, field, value, ex = expiration)
            elif absolute_expiration is not None:
                await self.client.hsetex(key, field, value, exat = absolute_expiration)

    async def set_and_hash_set(self, set_key: str, set_value: Any, set_expiration: int, hash_set_key: str, hash_set_field: str, hash_set_value: Any, hash_set_expiration: int):
        async with self.client.pipeline() as pipeline:
            set_value = serialize(set_value)
            hash_set_value = serialize(hash_set_value)

            await pipeline.set(set_key, set_value, ex = set_expiration)
            await pipeline.hsetex(hash_set_key, hash_set_field, hash_set_value, ex = hash_set_expiration)

            await pipeline.execute()

    async def hash_get_all(self, key: str) -> Any:
        value = await self.client.hgetall(key)
        result = {}

        if value is not None:
            for key in value.keys():
                result[key.decode()] = deserialize(value[key])

        return result

    async def hash_get_all_multiple(self, *keys: str) -> list[dict]:
        async with self.client.pipeline() as pipeline:
            for key in keys:
                await pipeline.hgetall(key)

            values = await pipeline.execute()

        result = []

        for value in values:
            if value is not None:
                item = {}

                for key in value.keys():
                    item[key.decode()] = deserialize(value[key])

                result.append(item)
            else:
                result.append(None)

        return result

    async def delete(self, key: str) -> bool:
        return await self.client.delete(key) > 0

    async def hash_delete(self, key: str, field: str) -> bool:
        value = await self.client.hdel(key, field)
        return value > 0

    async def publish(self, channel: str, message: Any):
        message = serialize(message)
        await self.client.publish(channel, message)

    def lock(self, key: str, *, timeout: int = 60):
        return self.client.lock(f"{key}:lock", timeout = timeout)

    async def subscribe(self, channel: str):
        async with self.client.pubsub(ignore_subscribe_messages = True) as pubsub:
            await pubsub.subscribe(channel)

            async for message in pubsub.listen():
                yield deserialize(message["data"])