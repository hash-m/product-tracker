"""
   !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
   FOR FUNCTIONS WITH JUST PURE REUSABLE SQL QUERIES
   !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
"""
import logging
import aiosqlite

from bot.database.connection import Database

logger = logging.getLogger(__name__)

#Get all snapshots of a product. Newest snapshot is the first in the list.
async def get_snapshots(product_id):
    db = await Database().get_connection()

    try:
        return await db.execute_fetchall(
            "SELECT * FROM product_changes WHERE product_id = ? ORDER BY captured_at ASC",
            (product_id,)
        )
    except aiosqlite.OperationalError as e:
        logger.exception(f"Failed to fetch products to poll: {e}")
        return []
    except aiosqlite.Error as e:
        logger.exception(f"Database error: {e}")
        return []
    

async def get_products_user_is_watching(user_id):
    db = await Database().get_connection()
    
    try:
        return await db.execute_fetchall(
            """
            SELECT p.id,
                   p.url,
                   c.name,
                   c.current_price,
                   c.available
            FROM   users_watching uw
            JOIN   products p
                   ON p.id = uw.product_id
            LEFT JOIN product_changes c
                   ON c.id = (
                       SELECT id
                       FROM   product_changes
                       WHERE  product_id = p.id
                       ORDER  BY captured_at DESC, id DESC
                       LIMIT  1
                   )
            WHERE  uw.user_id = ?
            """,
            (user_id,)
        )
    except aiosqlite.OperationalError as e:
        logger.exception(f"Failed to fetch products to poll: {e}")
        return []
    except aiosqlite.Error as e:
        logger.exception(f"Database error: {e}")
        return []
    
async def get_product(url):
    db = await Database().get_connection()
    
    try:
        async with db.execute("SELECT * FROM products WHERE url = ?", (url,)) as cursor:
            return await cursor.fetchone()
    except aiosqlite.OperationalError as e:
        logger.exception(f"Failed to fetch products to poll: {e}")
        raise
    except aiosqlite.Error as e:
        logger.exception(f"Database error: {e}")
        raise

async def create_user_if_dont_exist(user_id):
    db = await Database().get_connection()

    await db.execute(
        """
        INSERT OR IGNORE INTO users(id)
        VALUES(?)
        """,
        (user_id,)
    )

    await db.commit()