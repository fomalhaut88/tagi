import logging
import asyncio

from telegram.ext import Application

from .settings import settings
from .handlers import manager as handler_manager


_app = None


async def init():
    global _app

    if _app is None:
        _app = Application.builder() \
            .token(settings.telegram_bot_token) \
            .concurrent_updates(settings.telegram_concurrent_updates) \
            .build()
        handler_manager.attach(_app)
    else:
        logging.warning("Bot application is already initialized")


async def close():
    global _app

    if _app is not None:
        _app = None
    else:
        logging.warning("Bot application is not initialized")


def get_application() -> Application:
    if _app is not None:
        return _app
    else:
        raise ValueError("Bot application is not initialized")


async def run():
    async with _app:
        await _app.start()
        try:
            await _app.updater.start_polling()
            await asyncio.Event().wait()
        finally:
            await _app.updater.stop()
            await _app.stop()
