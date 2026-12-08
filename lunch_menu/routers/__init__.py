from contextlib import asynccontextmanager
from fastapi import APIRouter, FastAPI
from lunch_menu.models.settings import Settings
from lunch_menu.services.http_client import HttpClient
from lunch_menu.services.logger import Logger
from lunch_menu.services.lunch_menu import LunchMenuService
from lunch_menu.services.redis_client import RedisClient
from lunch_menu.services.user import UserService
from .menu import router as menu_router
from .user import router as user_router
from .voting import router as voting_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()
    logger = Logger()

    await RedisClient.initialize(settings, logger)
    await HttpClient.initialize(settings, logger)
    await UserService.initialize(settings, logger)
    await LunchMenuService.initialize(settings, logger)

    yield 

    await RedisClient.close()
    await HttpClient.close()

router = APIRouter(lifespan = lifespan)

router.include_router(menu_router)
router.include_router(user_router)
router.include_router(voting_router)
