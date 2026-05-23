from __future__ import annotations

from html import escape
import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from config import Settings
from database import Database
from keyboards.menu import admin_order_keyboard

router = Router()

STATUS_LABELS = {
    "new": "🆕 Новый",
    "packing": "📦 В сборке",
    "ready": "✅ Готов к выдаче",
    "done": "🤝 Выдан",
}


def is_admin(user_id: int, config: Settings) -> bool:
    """Проверяет, является ли пользователь администратором."""
    return user_id == config.admin_id


def build_order_details(order: dict) -> str:
    """Формирует детальную карточку заказа."""
    item_lines = "\n".join(
        f"• {escape(item['product_title'])} × {item['quantity']} = "
        f"{item['quantity'] * item['price']} ₽"
        for item in order["items"]
    )
    status = STATUS_LABELS.get(order["status"], order["status"])
    username = f"@{order['username']}" if order["username"] else "не указан"
    return (
        f"<b>Заказ #{order['id']}</b>\n\n"
        f"{item_lines}\n\n"
        f"<b>Итого:</b> {order['total_amount']} ₽\n"
        f"<b>Статус:</b> {status}\n"
        f"<b>Имя:</b> {escape(order['full_name'])}\n"
        f"<b>Телефон:</b> {escape(order['phone'])}\n"
        f"<b>Получение:</b> {escape(order['delivery_method'])}\n"
        f"<b>Адрес:</b> {escape(order['address'])}\n"
        f"<b>Комментарий:</b> {escape(order['comment'])}\n"
        f"<b>Username:</b> {escape(username)}"
    )


@router.message(Command("orders"))
async def show_recent_orders(message: Message, db: Database, config: Settings) -> None:
    """Показывает последние заказы администратору."""
    if not is_admin(message.from_user.id, config):
        await message.answer("Команда доступна только администратору.")
        return

    orders = await db.get_recent_orders()
    if not orders:
        await message.answer("Заказов пока нет.")
        return

    lines = ["<b>Последние заказы</b>\n"]
    for order in orders:
        status = STATUS_LABELS.get(order["status"], order["status"])
        lines.append(
            f"#{order['id']} - {escape(order['full_name'])} - "
            f"{order['total_amount']} ₽ - {status}"
        )
    await message.answer("\n".join(lines))


@router.message(Command("order"))
async def show_order_details(message: Message, db: Database, config: Settings) -> None:
    """Показывает заказ по команде /order 123."""
    if not is_admin(message.from_user.id, config):
        await message.answer("Команда доступна только администратору.")
        return

    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Использование: /order 123")
        return

    order = await db.get_order(int(parts[1]))
    if order is None:
        await message.answer("Заказ не найден.")
        return

    await message.answer(
        build_order_details(order),
        reply_markup=admin_order_keyboard(order["id"]),
    )


@router.callback_query(F.data.startswith("admin_status:"))
async def change_order_status(
    callback: CallbackQuery,
    bot: Bot,
    db: Database,
    config: Settings,
) -> None:
    """Меняет статус заказа из админского сообщения."""
    if not is_admin(callback.from_user.id, config):
        await callback.answer("Недостаточно прав", show_alert=True)
        return

    _, order_id_raw, status = callback.data.split(":")
    if status not in STATUS_LABELS:
        await callback.answer("Неизвестный статус", show_alert=True)
        return

    order_id = int(order_id_raw)
    updated = await db.update_order_status(order_id, status)
    if not updated:
        await callback.answer("Заказ не найден", show_alert=True)
        return

    order = await db.get_order(order_id)
    if order:
        await callback.message.edit_text(
            build_order_details(order),
            reply_markup=admin_order_keyboard(order_id),
        )
        try:
            await bot.send_message(
                order["user_id"],
                f"Статус заказа #{order_id} обновлён: <b>{STATUS_LABELS[status]}</b>",
            )
        except Exception:
            logging.exception("Не удалось отправить клиенту обновление статуса заказа")
    await callback.answer(f"Статус: {STATUS_LABELS[status]}")
