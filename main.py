import asyncio
import logging

import handlers.payload as pd
from aiogram import Bot, Dispatcher
from config.config import load_config, Config





async def main():
    config : Config = load_config()

    logger = logging.getLogger()
    logging.basicConfig(level=logging.getLevelName(config.log.level), format=config.log.format)
    logger.info("Starting Bot")

    bot = Bot(token=config.bot.token)

    dp = Dispatcher()
    
    dp.include_router(pd.router)
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())