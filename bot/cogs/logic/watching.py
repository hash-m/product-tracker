import logging
import aiosqlite
import time

from bot.database.queries    import get_product,create_user_if_dont_exist, get_products_user_is_watching
from bot.database.connection import Database

logger = logging.getLogger(__name__)

async def create_product(url):
    db        = await Database().get_connection()

    try:
        cursor = await db.execute(
            """
            INSERT INTO products (url)
            VALUES (?)
            """, 
            (url,)
        )
        await db.commit()  

        return cursor.lastrowid
    except aiosqlite.IntegrityError:
        logger.exception("Already tracking this URL")
        raise
    except aiosqlite.Error as e:
        await db.rollback()
        logger.exception(f"Database error: {e}\nProduct entry not added")
        raise

async def add_to_poll_schedule(product_id):
    db        = await Database().get_connection()
    poll_time = time.time() + 90
    poll_time = time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime(poll_time))

    try:
        await db.execute(
            """
            INSERT INTO poll_schedule (product_id,next_poll_at)
            VALUES (?,?) 

            ON CONFLICT(product_id) DO 
                UPDATE SET 
                    next_poll_at = MIN(next_poll_at,excluded.next_poll_at),
                    strikes      = 0,
                    stop_reason  = NULL
            """, 
            (product_id, poll_time)
        )
        await db.commit()  
    except aiosqlite.Error as e:
        await db.rollback()
        logger.exception("Could not add product %s to poll schedule", product_id)
        raise

async def create_watch(user_id,product_id,channel_id):
    db = await Database().get_connection()

    try:
        await db.execute(
            """
            INSERT INTO users_watching (user_id,product_id,channel_id)
            VALUES (?, ?, ?)
            """,
            (user_id,product_id,channel_id)
        )
        await db.commit()
    except aiosqlite.IntegrityError:
        raise
    except aiosqlite.Error as e:
        await db.rollback()
        logger.exception(f"Database error: {e}\nWatch not added")
        raise

async def delete_watch(user_id,product_id):
    db = await Database().get_connection()

    try:
        cursor = await db.execute(
            """
            DELETE FROM users_watching
            WHERE user_id = ? AND product_id = ?
            """, 
            (user_id,product_id)
        )
        await db.commit()

        if cursor.rowcount > 0:
            return "Successfully deleted product from watchlist."
        else:
            return "No product found to be deleted."
    except aiosqlite.Error as e:
        await db.rollback()
        logger.exception(f"Database error: {e}")
        raise

async def get_product_watches(product_id):
    db = await Database().get_connection()

    try:
        return await db.execute_fetchall(
            """
            SELECT *
            FROM users_watching
            WHERE product_id = ?
            """, 
            (product_id,)
        )
    except aiosqlite.Error as e:
        await db.rollback()
        logger.exception(f"Database Error: {e}")
        raise

async def slowdown_product_poll(product_id):
    db = await Database().get_connection()

    try:
        await db.execute(
            """
            UPDATE poll_schedule
            SET poll_interval = 86400 -- 24 hours
            WHERE product_id = ?            """, 
            (product_id,)
        )
        await db.commit()
    except aiosqlite.Error as e:
        await db.rollback()
        logger.exception(f"Database Error: {e}")
        raise

async def delete_user(user_id):
    db = await Database().get_connection()

    try:
        await db.execute(
            """
            DELETE FROM users
            WHERE id = ?
            """, 
            (user_id,)
        )
        await db.commit()
    except aiosqlite.Error as e:
        await db.rollback()
        logger.exception(f"Database Error: {e}")
        raise

async def watch_product(url,channel_id,user_id):

    try:
        product = await get_product(url)
        
        if product:
            product_id = product[0]
        else:
            product_id = await create_product(url)
        
        await create_user_if_dont_exist(user_id)    
        await create_watch(user_id,product_id,channel_id)
        await add_to_poll_schedule(product_id)
        return "Success"
    except aiosqlite.IntegrityError:
        return "Already Watching"
    except aiosqlite.Error:
        return "Error"



async def unwatch_product(url,user_id):
    try:
        product = await get_product(url)

        if not product:
            return "Error"

        product_id = product[0]
        result = await delete_watch(user_id,product_id)

        if result == "Error":
            return result
        
        watches = await get_product_watches(product_id)

        if not watches:
            await slowdown_product_poll(product_id)

        if not await get_products_user_is_watching(user_id):
            await delete_user(user_id)
        
        return result
    except (IndexError,aiosqlite.Error):
        return "Error" 