import asyncio
import logging

from src.settings import settings
from src.db import init as init_db
from src.llm import init as init_llm, close as close_llm
from src.bot import run as run_bot, init as init_bot


logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


async def main():
    await init_db()
    await init_llm()
    await init_bot()

    try:
        await run_bot()
    finally:
        await close_llm()


if __name__ == "__main__":
    asyncio.run(main())
