from typing import Annotated
from fastapi import Depends
from bs4 import BeautifulSoup
from httpx import AsyncClient
from lunch_menu.models.settings import Settings
from lunch_menu.services.logger import Logger

class HttpClient:
    @classmethod
    async def initialize(self, settings: Settings, logger: Logger):
        headers = {}

        if settings.user_agent is not None:
            headers["User-agent"] = settings.user_agent

        self.client = AsyncClient(http2 = True, timeout = settings.http_timeout, headers = headers)

    @classmethod
    async def close(self):
        await self.client.aclose()
        del self.client

    def __init__(self, logger: Annotated[Logger, Depends()]):
        self.logger = logger

    async def fetch(self, url: str) -> BeautifulSoup:
        self.logger.info(f"fetch {url}")

        response = await self.client.get(url)
        soup = BeautifulSoup(response.text, features = "lxml")

        return soup