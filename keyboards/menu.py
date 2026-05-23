from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from products import CATEGORIES, PRODUCT_SETS, Product, get_product


def main_menu_keyboard() -> InlineKeyboardMarkup:
    """Главное меню магазина."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🛍 Каталог", callback_data="catalog")
    builder.button(text="✨ Готовые наборы", callback_data="sets")
    builder.button(text="🧺 Корзина", callback_data="cart")
    builder.button(text="📦 Мои заказы", callback_data="my_orders")
    builder.button(text="🚚 Доставка", callback_data="delivery")
    builder.button(text="📞 Контакты", callback_data="contacts")
    builder.adjust(2, 2, 2)
    return builder.as_markup()


def category_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура категорий."""
    builder = InlineKeyboardBuilder()
    for category in CATEGORIES:
        builder.button(text=category.title, callback_data=f"category:{category.id}")
    builder.button(text="🏠 В меню", callback_data="menu")
    builder.adjust(1)
    return builder.as_markup()


def product_list_keyboard(products: list[Product], category_id: str) -> InlineKeyboardMarkup:
    """Клавиатура списка товаров."""
    builder = InlineKeyboardBuilder()
    for product in products:
        builder.button(
            text=f"{product.title} - {product.price} ₽",
            callback_data=f"product:{product.id}",
        )
    builder.button(text="⬅️ Назад к категориям", callback_data="catalog")
    builder.button(text="🧺 Корзина", callback_data="cart")
    builder.button(text="🏠 В меню", callback_data="menu")
    builder.adjust(1)
    return builder.as_markup()


def product_keyboard(product_id: int, category_id: str) -> InlineKeyboardMarkup:
    """Клавиатура карточки товара."""
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Добавить в корзину", callback_data=f"cart_add:{product_id}")
    builder.button(text="⬅️ Назад к товарам", callback_data=f"category:{category_id}")
    builder.button(text="🧺 Корзина", callback_data="cart")
    builder.button(text="🏠 В меню", callback_data="menu")
    builder.adjust(1)
    return builder.as_markup()


def cart_keyboard(cart: dict[int, int]) -> InlineKeyboardMarkup:
    """Клавиатура управления корзиной."""
    builder = InlineKeyboardBuilder()
    for product_id in cart:
        product = get_product(product_id)
        title = product.title[:18] if product else str(product_id)
        builder.button(text=f"➖ {title}", callback_data=f"cart_dec:{product_id}")
        builder.button(text=f"➕ {title}", callback_data=f"cart_inc:{product_id}")
    builder.button(text="✅ Оформить заказ", callback_data="checkout")
    builder.button(text="🧹 Очистить корзину", callback_data="cart_clear")
    builder.button(text="🛍 Каталог", callback_data="catalog")
    builder.button(text="🏠 В меню", callback_data="menu")
    builder.adjust(*([2] * len(cart)), 1, 1, 2)
    return builder.as_markup()


def empty_cart_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура пустой корзины."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🛍 Перейти в каталог", callback_data="catalog")
    builder.button(text="🏠 В меню", callback_data="menu")
    builder.adjust(1, 1)
    return builder.as_markup()


def delivery_method_keyboard() -> InlineKeyboardMarkup:
    """Выбор способа получения заказа."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🏬 Самовывоз", callback_data="delivery_method:pickup")
    builder.button(text="🚚 Доставка", callback_data="delivery_method:courier")
    builder.button(text="Отменить", callback_data="cancel_checkout")
    builder.adjust(1)
    return builder.as_markup()


def checkout_step_keyboard() -> InlineKeyboardMarkup:
    """Кнопка отмены оформления заказа."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Отменить оформление", callback_data="cancel_checkout")
    return builder.as_markup()


def order_confirmation_keyboard() -> InlineKeyboardMarkup:
    """Подтверждение заказа."""
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Подтвердить заказ", callback_data="order_confirm")
    builder.button(text="🧺 Вернуться в корзину", callback_data="cart")
    builder.button(text="Отменить оформление", callback_data="cancel_checkout")
    builder.adjust(1, 1, 1)
    return builder.as_markup()


def back_to_menu_keyboard() -> InlineKeyboardMarkup:
    """Кнопка возврата в меню."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🏠 В меню", callback_data="menu")
    return builder.as_markup()


def admin_order_keyboard(order_id: int) -> InlineKeyboardMarkup:
    """Кнопки смены статуса для администратора."""
    builder = InlineKeyboardBuilder()
    builder.button(text="📦 В сборке", callback_data=f"admin_status:{order_id}:packing")
    builder.button(text="✅ Готов", callback_data=f"admin_status:{order_id}:ready")
    builder.button(text="🤝 Выдан", callback_data=f"admin_status:{order_id}:done")
    builder.adjust(1)
    return builder.as_markup()


def product_sets_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура готовых наборов."""
    builder = InlineKeyboardBuilder()
    for product_set in PRODUCT_SETS:
        builder.button(text=product_set.title, callback_data=f"set:{product_set.id}")
    builder.button(text="🛍 Каталог", callback_data="catalog")
    builder.button(text="🏠 В меню", callback_data="menu")
    builder.adjust(1)
    return builder.as_markup()


def product_set_keyboard(set_id: str) -> InlineKeyboardMarkup:
    """Клавиатура карточки готового набора."""
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Добавить набор в корзину", callback_data=f"set_add:{set_id}")
    builder.button(text="✨ Все наборы", callback_data="sets")
    builder.button(text="🧺 Корзина", callback_data="cart")
    builder.adjust(1)
    return builder.as_markup()
