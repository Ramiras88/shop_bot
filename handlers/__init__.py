from aiogram import Dispatcher

from .admin import router as admin_router
from .common import router as common_router
from .errors import router as errors_router


def setup_routers(dp: Dispatcher) -> None:
    """Подключает роутеры."""
    dp.include_router(admin_router)
    dp.include_router(common_router)
    dp.include_router(errors_router)
