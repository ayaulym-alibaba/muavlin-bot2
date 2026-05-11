from db.sqlite import get_user, create_user, update_username, get_user_count


async def get_or_create_user(user_id: int, username: str | None) -> dict:
    """
    Fetch existing user or register a new one.

    On first contact:
      - generates a permanent internal_code (e.g. U-00042)
      - stores user in DB

    On subsequent contacts:
      - returns existing record
      - silently updates username if it changed
    """
    user = await get_user(user_id)

    if user is None:
        # Sequential code: count existing users, pad to 5 digits
        count = await get_user_count()
        internal_code = f"#u{(count + 1):05d}"

        await create_user(user_id, username, internal_code)
        user = {
            "user_id": user_id,
            "username": username,
            "internal_code": internal_code,
        }
    else:
        # Keep username fresh (Telegram usernames can change anytime)
        if user["username"] != username:
            await update_username(user_id, username)
            user["username"] = username

    return user