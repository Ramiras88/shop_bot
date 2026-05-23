from __future__ import annotations

import aiosqlite


class Database:
    """SQLite-слой для заказов магазина."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    async def init(self) -> None:
        """Создаёт таблицы при первом запуске."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    username TEXT,
                    full_name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    delivery_method TEXT NOT NULL,
                    address TEXT NOT NULL,
                    comment TEXT NOT NULL,
                    total_amount INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'new',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS order_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    product_id INTEGER NOT NULL,
                    product_title TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    price INTEGER NOT NULL,
                    FOREIGN KEY(order_id) REFERENCES orders(id)
                )
                """
            )
            await db.commit()

    async def add_order(
        self,
        user_id: int,
        username: str | None,
        full_name: str,
        phone: str,
        delivery_method: str,
        address: str,
        comment: str,
        total_amount: int,
        items: list[dict[str, int | str]],
    ) -> int:
        """Создаёт заказ и возвращает его номер."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                INSERT INTO orders (
                    user_id, username, full_name, phone, delivery_method,
                    address, comment, total_amount
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    username,
                    full_name,
                    phone,
                    delivery_method,
                    address,
                    comment,
                    total_amount,
                ),
            )
            order_id = int(cursor.lastrowid)

            await db.executemany(
                """
                INSERT INTO order_items (
                    order_id, product_id, product_title, quantity, price
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        order_id,
                        item["product_id"],
                        item["product_title"],
                        item["quantity"],
                        item["price"],
                    )
                    for item in items
                ],
            )
            await db.commit()
            return order_id

    async def get_user_orders(self, user_id: int, limit: int = 5) -> list[dict]:
        """Возвращает последние заказы пользователя."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """
                SELECT id, total_amount, status, created_at
                FROM orders
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (user_id, limit),
            ) as cursor:
                return [dict(row) for row in await cursor.fetchall()]

    async def get_recent_orders(self, limit: int = 10) -> list[dict]:
        """Возвращает последние заказы для администратора."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """
                SELECT id, full_name, phone, total_amount, status, created_at
                FROM orders
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ) as cursor:
                return [dict(row) for row in await cursor.fetchall()]

    async def get_order(self, order_id: int) -> dict | None:
        """Возвращает заказ с товарами."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM orders WHERE id = ?",
                (order_id,),
            ) as cursor:
                order = await cursor.fetchone()

            if order is None:
                return None

            async with db.execute(
                """
                SELECT product_title, quantity, price
                FROM order_items
                WHERE order_id = ?
                """,
                (order_id,),
            ) as cursor:
                items = [dict(row) for row in await cursor.fetchall()]

            result = dict(order)
            result["items"] = items
            return result

    async def update_order_status(self, order_id: int, status: str) -> bool:
        """Обновляет статус заказа."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "UPDATE orders SET status = ? WHERE id = ?",
                (status, order_id),
            )
            await db.commit()
            return cursor.rowcount > 0
