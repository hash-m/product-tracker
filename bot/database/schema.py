from bot.config              import DB_PATH, POLL_INTERVAL
from bot.database.connection import Database

async def init():
    db = Database()
    await db.connect(DB_PATH)

async def create_tables():
    DB_CONNECTION = await Database().get_connection()
    await DB_CONNECTION.execute("PRAGMA foreign_keys = ON")
    
    cursor = await DB_CONNECTION.cursor()
    

    #user table exists incase i add more features which are user focused (currencies,timezone,etc.)
    await cursor.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY
        )
        """)

    #product table exists to store non changeable (excluding name) product information
    await cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id          INTEGER PRIMARY KEY,
            url         TEXT NOT NULL UNIQUE
        )
        """)

    await cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS poll_schedule (
        product_id   INTEGER PRIMARY KEY,
        next_poll_at TIMESTAMP,
        interval     INTEGER NOT NULL DEFAULT {int(POLL_INTERVAL)},
        strikes      INTEGER NOT NULL DEFAULT 0,
        stop_reason  TEXT,

        FOREIGN KEY(product_id)
            REFERENCES products(id)
            ON DELETE CASCADE
    )
    """)

    await cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS product_changes (
            id            INTEGER PRIMARY KEY,
            product_id    INTEGER NOT NULL,
            name          TEXT NOT NULL,
            regular_price REAL NOT NULL,
            current_price REAL NOT NULL,
            available     BOOLEAN,
            captured_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(product_id)
                REFERENCES products(id)
                ON DELETE CASCADE
        )
        """)

    await cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS alerts (
            id           INTEGER PRIMARY KEY,
            product_id   INTEGER NOT NULL,
            user_id      INTEGER NOT NULL,
            target       TEXT NOT NULL,
            trigger      REAL NOT NULL,
            triggered    BOOLEAN DEFAULT FALSE,

            UNIQUE(product_id, user_id, target),

            FOREIGN KEY(product_id)
                REFERENCES products(id)
                ON DELETE CASCADE,

            FOREIGN KEY(user_id)
                REFERENCES users(id)
                ON DELETE CASCADE
        )
        """)

    await cursor.execute("""
        CREATE TABLE IF NOT EXISTS users_watching (
            user_id     INTEGER NOT NULL,
            product_id  INTEGER NOT NULL,
            channel_id  TEXT NOT NULL,

            PRIMARY KEY(user_id, product_id),

            FOREIGN KEY(user_id)
                REFERENCES users(id)
                ON DELETE CASCADE,

            FOREIGN KEY(product_id)
                REFERENCES products(id)
                ON DELETE CASCADE
        )
    """)
    
    await DB_CONNECTION.commit()