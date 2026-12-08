from typing import Annotated, AsyncGenerator
from fastapi import Depends
from datetime import date, datetime, timedelta
from lunch_menu.services.redis_client import RedisClient

class VotingService:
    def __init__(self, redis_client: Annotated[RedisClient, Depends()]):
        self.redis_client = redis_client

    async def get_votes(self, *, target_date: str | date | None = None) -> dict:
        result = {}
        votes, users = await self.redis_client.hash_get_all_multiple("votes", "users")

        if target_date is not None:
            target_date = str(target_date)
            result[target_date] = {}

        for key in sorted(votes.keys(), key = votes.get):
            date, establishment, user_id = key.split(":")

            if target_date is not None and date != target_date:
                continue

            if date not in result:
                result[date] = {}

            if establishment not in result[date]:
                result[date][establishment] = []

            if user_id in users:
                result[date][establishment].append({"id": user_id, **users[user_id]})

        return result

    async def vote(self, user_id: str, date: date, establishment: str):
        field = f"{date}:{establishment}:{user_id}"
        vote_exists = await self.redis_client.hash_delete("votes", field)

        if not vote_exists:
            now = datetime.now()
            end_of_week = now.replace(hour = 0, minute = 0, second = 0, microsecond = 0) + timedelta(days = 7 - now.weekday())

            await self.redis_client.hash_set("votes", field, now.isoformat(), absolute_expiration = end_of_week)

        votes = await self.get_votes(target_date = date)
        await self.redis_client.publish("votes", votes)

    async def listen(self) -> AsyncGenerator[dict]:
        votes = await self.get_votes()
        yield votes

        async for votes in self.redis_client.subscribe("votes"):
            yield votes