import aiosqlite

DB_PATH = "users.db"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id       INTEGER PRIMARY KEY,
                username      TEXT,
                internal_code TEXT NOT NULL UNIQUE,
                banned        INTEGER NOT NULL DEFAULT 0
            )
        """)
        # Миграция: добавить колонку banned если её нет (старая БД)
        try:
            await db.execute("ALTER TABLE users ADD COLUMN banned INTEGER NOT NULL DEFAULT 0")
        except Exception:
            pass  # колонка уже есть
        await db.execute("""
            CREATE TABLE IF NOT EXISTS threads (
                user_id         INTEGER PRIMARY KEY,
                last_message_id INTEGER NOT NULL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS message_map (
                message_id INTEGER PRIMARY KEY,
                user_id    INTEGER NOT NULL
            )
        """)
        await db.commit()


# -- User CRUD ----------------------------------------------------------------

async def get_user(user_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT user_id, username, internal_code, banned FROM users WHERE user_id = ?",
            (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return {"user_id": row[0], "username": row[1], "internal_code": row[2], "banned": bool(row[3])}
    return None


async def create_user(user_id: int, username: str | None, internal_code: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO users (user_id, username, internal_code, banned) VALUES (?, ?, ?, 0)",
            (user_id, username, internal_code)
        )
        await db.commit()


async def update_username(user_id: int, username: str | None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET username = ? WHERE user_id = ?", (username, user_id))
        await db.commit()


async def get_user_count() -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as cursor:
            row = await cursor.fetchone()
            return row[0]


async def set_banned(user_id: int, banned: bool):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET banned = ? WHERE user_id = ?", (int(banned), user_id))
        await db.commit()


# -- Thread tracking ----------------------------------------------------------

async def get_last_message_id(user_id: int) -> int | None:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT last_message_id FROM threads WHERE user_id = ?", (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else None


async def set_last_message_id(user_id: int, message_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO threads (user_id, last_message_id) VALUES (?, ?)
               ON CONFLICT(user_id) DO UPDATE SET last_message_id = excluded.last_message_id""",
            (user_id, message_id)
        )
        await db.commit()


# -- Message map --------------------------------------------------------------

async def save_message_map(message_id: int, user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO message_map (message_id, user_id) VALUES (?, ?)",
            (message_id, user_id)
        )
        await db.commit()


async def get_user_id_by_message(message_id: int) -> int | None:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT user_id FROM message_map WHERE message_id = ?", (message_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else None