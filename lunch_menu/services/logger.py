from logging import getLogger

logger = getLogger("uvicorn.error")

class Logger:
    def info(self, text: str):
        logger.info(text)