import random
import logging
import asyncio
import aiosqlite
import time

from bot.database.connection import Database
from bot.database.queries    import get_snapshots
from bot.config              import POLL_INTERVAL

logger = logging.getLogger(__name__)


#TODO: add a feature where the bot stops polling a product if it keeps throwing specific errors during sraping
async def update_poll(product_tuple,poll_interval=POLL_INTERVAL):
    db         = await Database().get_connection()
    jitter     = int(poll_interval * 0.2)
    poll_time  = time.time() + poll_interval
    poll_time += random.randint(-jitter,jitter)
    poll_time  = time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime(poll_time))
    product_id = product_tuple['product_id']
 

    for attempt in range(5):
        try:
            await db.execute("UPDATE poll_schedule SET next_poll_at = ? WHERE product_id = ?", (poll_time, product_id))
            await db.commit()
            return
        except aiosqlite.OperationalError as e:
            if "locked" in str(e).lower() and attempt < 4:
                await asyncio.sleep(0.1 * (2 ** attempt)) #retry w/ exponential time
                continue
            raise 
        except aiosqlite.Error as e:
            logger.exception(f"Database error: {e}")
            raise

def is_different_snapshot(last_snapshot,new_snapshot):
    if not last_snapshot:
        return True

    return (last_snapshot["current_price"] != new_snapshot["FinalPrice"]) or \
           (last_snapshot["regular_price"] != new_snapshot["InitialPrice"]) or \
           (last_snapshot["available"] != new_snapshot["Available"]) or \
           (last_snapshot["name"] != new_snapshot["Name"])


async def save_snapshot(product_id,product_data):
    snapshots = await get_snapshots(product_id)
    
    last_snapshot = snapshots[0] if snapshots else None

    if not is_different_snapshot(last_snapshot,product_data):
        return
    
    db = await Database().get_connection()
    try:
        await db.execute("INSERT INTO product_changes(product_id,name,regular_price,current_price,available) VALUES (?,?,?,?,?)",
                        (product_id, product_data["Name"], product_data["InitialPrice"], product_data["FinalPrice"], product_data["Available"])
                        )
        await db.commit()
    except aiosqlite.Error as e:
        await db.rollback()
        logger.exception(f"Database error: {e}\n new snapshot not added")
