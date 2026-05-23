import logging

from aiogram import Router
from aiogram.types import ErrorEvent

from keyboards.menu import main_menu_keyboard

router = Router()


@router.error()
async def handle_errors(event: ErrorEvent) -> bool:
    """Глобальная обработка ошибок."""
    logging.exception("Unhandled bot error", exc_info=event.exception)

    update = event.update
    if update.message:
        await update.message.answer(
            "Произошла непредвиденная ошибка. Попробуйте ещё раз.",
            reply_markup=main_menu_keyboard(),
        )
    elif update.callback_query and update.callback_query.message:
        await update.callback_query.message.answer(
            "Произошла непредвиденная ошибка. Попробуйте ещё раз.",
            reply_markup=main_menu_keyboard(),
        )
        await update.callback_query.answer("Ошибка", show_alert=False)

    return True
