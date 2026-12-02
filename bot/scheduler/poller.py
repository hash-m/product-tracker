import asyncio
import aiosqlite
import logging

from bot.scraper             import scrape
from bot.database.connection import Database
from .update_db              import save_snapshot,update_poll
from .alerts_evaluator       import notify_eligible_users

logger = logging.getLogger(__name__)

async def get_products_to_poll():
    db = await Database().get_connection()
    
    try:
        return await db.execute_fetchall(
            """
            SELECT * 
            FROM   poll_schedule 
            WHERE  stop_reason IS NULL
            AND    next_poll_at <= datetime('now')
            """
        )
    except aiosqlite.OperationalError as e:
        logger.exception(f"Failed to fetch products to poll: {e}")
        return []
    except aiosqlite.Error as e:
        logger.exception(f"Database error: {e}")
        return []


async def get_url(product_id):
    db = await Database().get_connection()
    
    try:
        result = await db.execute_fetchall(
            """
            SELECT url 
            FROM   products 
            WHERE  id = ?
            """,
            (product_id,)
        )
        return result[0]["url"] if result else None
    except aiosqlite.OperationalError as e:
        logger.exception(f"Failed to fetch URL for product {product_id}: {e}")
        raise
    except aiosqlite.Error as e:
        logger.exception(f"Database error: {e}")
        raise


async def start_polling(stop_event):
    while not stop_event.is_set():
        products = await get_products_to_poll()
        for product in products:
            try:
                product_id = product["product_id"]
                url = await get_url(product_id)
                data = await scrape(url)
                await save_snapshot(product_id,data)
                await update_poll(product)
                await notify_eligible_users(product,data)
            except Exception as e:
                logger.exception(e)
                continue
        await asyncio.sleep(3)