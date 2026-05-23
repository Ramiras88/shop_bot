from __future__ import annotations

from html import escape

from aiogram import Bot, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from config import Settings
from database import Database
from keyboards.menu import (
    admin_order_keyboard,
    back_to_menu_keyboard,
    cart_keyboard,
    category_keyboard,
    checkout_step_keyboard,
    delivery_method_keyboard,
    empty_cart_keyboard,
    main_menu_keyboard,
    order_confirmation_keyboard,
    product_keyboard,
    product_list_keyboard,
    product_set_keyboard,
    product_sets_keyboard,
)
from products import (
    calculate_product_set_total,
    get_category,
    get_product,
    get_product_set,
    get_products_by_category,
)

router = Router()

STATUS_LABELS = {
    "new": "🆕 Новый",
    "packing": "📦 В сборке",
    "ready": "✅ Готов к выдаче",
    "done": "🤝 Выдан",
}

STATUS_FLOW = ["new", "packing", "ready", "done"]


class CheckoutForm(StatesGroup):
    """Состояния оформления заказа."""

    full_name = State()
    phone = State()
    delivery_method = State()
    address = State()
    comment = State()
    confirm = State()


def normalize_cart(raw_cart: dict | None) -> dict[int, int]:
    """Приводит корзину из FSM к удобному формату."""
    if not raw_cart:
        return {}
    return {int(product_id): int(quantity) for product_id, quantity in raw_cart.items()}


async def get_cart(state: FSMContext) -> dict[int, int]:
    """Возвращает корзину пользователя."""
    data = await state.get_data()
    return normalize_cart(data.get("cart"))


async def save_cart(state: FSMContext, cart: dict[int, int]) -> None:
    """Сохраняет корзину в FSM."""
    await state.update_data(cart={str(key): value for key, value in cart.items()})


def calculate_cart(cart: dict[int, int]) -> tuple[list[dict[str, int | str]], int]:
    """Формирует список товаров корзины и итоговую сумму."""
    items: list[dict[str, int | str]] = []
    total = 0
    for product_id, quantity in cart.items():
        product = get_product(product_id)
        if product is None:
            continue
        amount = product.price * quantity
        total += amount
        items.append(
            {
                "product_id": product.id,
                "product_title": product.title,
                "quantity": quantity,
                "price": product.price,
                "amount": amount,
            }
        )
    return items, total


def build_welcome_text(config: Settings) -> str:
    """Стартовый текст магазина."""
    return (
        f"Добро пожаловать в <b>{escape(config.shop_name)}</b>.\n\n"
        "Выберите товары в каталоге, соберите корзину или добавьте готовый набор. "
        "В демо-версии оплата предполагается при получении."
    )


def build_product_text(product_id: int) -> str:
    """Текст карточки товара."""
    product = get_product(product_id)
    if product is None:
        return "Товар не найден."
    return (
        f"<b>{escape(product.title)}</b>\n\n"
        f"{escape(product.description)}\n\n"
        f"<b>Цена:</b> {product.price} ₽\n"
        "<b>Наличие:</b> есть в демо-каталоге"
    )


def build_product_set_text(set_id: str) -> str:
    """Текст карточки готового набора."""
    product_set = get_product_set(set_id)
    if product_set is None:
        return "Набор не найден."

    product_lines = []
    for product_id in product_set.product_ids:
        product = get_product(product_id)
        if product:
            product_lines.append(f"• {escape(product.title)} - {product.price} ₽")

    total = calculate_product_set_total(product_set)
    return (
        f"<b>{escape(product_set.title)}</b>\n\n"
        f"{escape(product_set.description)}\n\n"
        "<b>В наборе:</b>\n"
        f"{chr(10).join(product_lines)}\n\n"
        f"<b>Стоимость набора:</b> {total} ₽"
    )


def build_cart_text(cart: dict[int, int]) -> str:
    """Текст корзины."""
    items, total = calculate_cart(cart)
    if not items:
        return "<b>Корзина пуста</b>\n\nПерейдите в каталог и добавьте товары."

    lines = ["<b>Ваша корзина</b>\n"]
    for item in items:
        lines.append(
            f"• {escape(str(item['product_title']))} × {item['quantity']} "
            f"= {item['amount']} ₽"
        )
    lines.append(f"\n<b>Итого:</b> {total} ₽")
    return "\n".join(lines)


def build_status_progress(status: str) -> str:
    """Формирует короткий прогресс заказа."""
    current_index = STATUS_FLOW.index(status) if status in STATUS_FLOW else 0
    chunks = []
    for index, status_key in enumerate(STATUS_FLOW):
        marker = "✓" if index <= current_index else "·"
        chunks.append(f"{marker} {STATUS_LABELS[status_key]}")
    return "\n".join(chunks)


def build_order_summary(data: dict, cart: dict[int, int]) -> str:
    """Итог перед подтверждением заказа."""
    cart_text = build_cart_text(cart)
    return (
        f"{cart_text}\n\n"
        "<b>Данные заказа</b>\n"
        f"<b>Имя:</b> {escape(data['full_name'])}\n"
        f"<b>Телефон:</b> {escape(data['phone'])}\n"
        f"<b>Получение:</b> {escape(data['delivery_method_label'])}\n"
        f"<b>Адрес:</b> {escape(data['address'])}\n"
        f"<b>Комментарий:</b> {escape(data['comment'])}"
    )


def build_admin_order_text(order_id: int, data: dict, cart: dict[int, int]) -> str:
    """Сообщение о заказе для администратора."""
    items, total = calculate_cart(cart)
    item_lines = "\n".join(
        f"• {escape(str(item['product_title']))} × {item['quantity']} = {item['amount']} ₽"
        for item in items
    )
    username = f"@{data['username']}" if data.get("username") else "не указан"
    return (
        f"<b>Новый заказ #{order_id}</b>\n\n"
        f"{item_lines}\n\n"
        f"<b>Итого:</b> {total} ₽\n"
        f"<b>Имя:</b> {escape(data['full_name'])}\n"
        f"<b>Телефон:</b> {escape(data['phone'])}\n"
        f"<b>Получение:</b> {escape(data['delivery_method_label'])}\n"
        f"<b>Адрес:</b> {escape(data['address'])}\n"
        f"<b>Комментарий:</b> {escape(data['comment'])}\n"
        f"<b>Пользователь:</b> {escape(data['telegram_full_name'])} "
        f"(ID: {data['user_id']})\n"
        f"<b>Username:</b> {escape(username)}"
    )


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, config: Settings) -> None:
    """Показывает главное меню."""
    await state.clear()
    await message.answer(build_welcome_text(config), reply_markup=main_menu_keyboard())


@router.callback_query(F.data == "menu")
async def open_menu(
    callback: CallbackQuery,
    state: FSMContext,
    config: Settings,
) -> None:
    """Возвращает пользователя в меню."""
    await state.set_state(None)
    await callback.message.edit_text(
        build_welcome_text(config),
        reply_markup=main_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "catalog")
async def show_catalog(callback: CallbackQuery) -> None:
    """Показывает категории каталога."""
    await callback.message.edit_text(
        "<b>Каталог</b>\n\nВыберите категорию товаров:",
        reply_markup=category_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "sets")
async def show_product_sets(callback: CallbackQuery) -> None:
    """Показывает готовые наборы."""
    await callback.message.edit_text(
        "<b>✨ Готовые наборы</b>\n\n"
        "Выберите набор, и бот добавит несколько подходящих товаров в корзину.",
        reply_markup=product_sets_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("set:"))
async def show_product_set(callback: CallbackQuery) -> None:
    """Показывает карточку готового набора."""
    set_id = callback.data.split(":")[1]
    product_set = get_product_set(set_id)
    if product_set is None:
        await callback.answer("Набор не найден", show_alert=True)
        return

    await callback.message.edit_text(
        build_product_set_text(set_id),
        reply_markup=product_set_keyboard(set_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("set_add:"))
async def add_product_set_to_cart(callback: CallbackQuery, state: FSMContext) -> None:
    """Добавляет готовый набор в корзину."""
    set_id = callback.data.split(":")[1]
    product_set = get_product_set(set_id)
    if product_set is None:
        await callback.answer("Набор не найден", show_alert=True)
        return

    cart = await get_cart(state)
    for product_id in product_set.product_ids:
        if get_product(product_id) is not None:
            cart[product_id] = cart.get(product_id, 0) + 1
    await save_cart(state, cart)
    await callback.answer("Набор добавлен в корзину")


@router.callback_query(F.data.startswith("category:"))
async def show_category(callback: CallbackQuery) -> None:
    """Показывает товары выбранной категории."""
    category_id = callback.data.split(":")[1]
    category = get_category(category_id)
    if category is None:
        await callback.answer("Категория не найдена", show_alert=True)
        return

    products = get_products_by_category(category_id)
    await callback.message.edit_text(
        f"<b>{escape(category.title)}</b>\n\nВыберите товар:",
        reply_markup=product_list_keyboard(products, category_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("product:"))
async def show_product(callback: CallbackQuery) -> None:
    """Показывает карточку товара."""
    product_id = int(callback.data.split(":")[1])
    product = get_product(product_id)
    if product is None:
        await callback.answer("Товар не найден", show_alert=True)
        return

    await callback.message.edit_text(
        build_product_text(product_id),
        reply_markup=product_keyboard(product.id, product.category_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cart_add:"))
async def add_to_cart(callback: CallbackQuery, state: FSMContext) -> None:
    """Добавляет товар в корзину."""
    product_id = int(callback.data.split(":")[1])
    if get_product(product_id) is None:
        await callback.answer("Товар не найден", show_alert=True)
        return

    cart = await get_cart(state)
    cart[product_id] = cart.get(product_id, 0) + 1
    await save_cart(state, cart)
    await callback.answer("Товар добавлен в корзину")


@router.callback_query(F.data == "cart")
async def show_cart(callback: CallbackQuery, state: FSMContext) -> None:
    """Показывает корзину."""
    cart = await get_cart(state)
    await callback.message.edit_text(
        build_cart_text(cart),
        reply_markup=cart_keyboard(cart) if cart else empty_cart_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cart_inc:"))
async def increase_cart_item(callback: CallbackQuery, state: FSMContext) -> None:
    """Увеличивает количество товара."""
    product_id = int(callback.data.split(":")[1])
    cart = await get_cart(state)
    if product_id in cart:
        cart[product_id] += 1
        await save_cart(state, cart)
    await show_cart(callback, state)


@router.callback_query(F.data.startswith("cart_dec:"))
async def decrease_cart_item(callback: CallbackQuery, state: FSMContext) -> None:
    """Уменьшает количество товара."""
    product_id = int(callback.data.split(":")[1])
    cart = await get_cart(state)
    if product_id in cart:
        cart[product_id] -= 1
        if cart[product_id] <= 0:
            cart.pop(product_id)
        await save_cart(state, cart)
    await show_cart(callback, state)


@router.callback_query(F.data == "cart_clear")
async def clear_cart(callback: CallbackQuery, state: FSMContext) -> None:
    """Очищает корзину."""
    await save_cart(state, {})
    await callback.message.edit_text(
        "<b>Корзина очищена</b>",
        reply_markup=empty_cart_keyboard(),
    )
    await callback.answer("Корзина очищена")


@router.callback_query(F.data == "checkout")
async def start_checkout(callback: CallbackQuery, state: FSMContext) -> None:
    """Запускает оформление заказа."""
    cart = await get_cart(state)
    if not cart:
        await callback.message.edit_text(
            build_cart_text(cart),
            reply_markup=empty_cart_keyboard(),
        )
        await callback.answer("Корзина пуста")
        return

    await state.set_state(CheckoutForm.full_name)
    await callback.message.edit_text(
        "Введите ваше имя:",
        reply_markup=checkout_step_keyboard(),
    )
    await callback.answer()


@router.message(CheckoutForm.full_name)
async def checkout_full_name(message: Message, state: FSMContext) -> None:
    """Получает имя покупателя."""
    full_name = (message.text or "").strip()
    if len(full_name) < 2:
        await message.answer("Пожалуйста, введите корректное имя.")
        return

    await state.update_data(full_name=full_name)
    await state.set_state(CheckoutForm.phone)
    await message.answer(
        "Введите номер телефона:",
        reply_markup=checkout_step_keyboard(),
    )


@router.message(CheckoutForm.phone)
async def checkout_phone(message: Message, state: FSMContext) -> None:
    """Получает телефон покупателя."""
    phone = (message.text or "").strip()
    normalized_phone = phone.replace(" ", "").replace("-", "")
    if len(normalized_phone) < 10:
        await message.answer("Пожалуйста, укажите корректный номер телефона.")
        return

    await state.update_data(phone=phone)
    await state.set_state(CheckoutForm.delivery_method)
    await message.answer(
        "Выберите способ получения:",
        reply_markup=delivery_method_keyboard(),
    )


@router.callback_query(CheckoutForm.delivery_method, F.data.startswith("delivery_method:"))
async def choose_delivery_method(callback: CallbackQuery, state: FSMContext) -> None:
    """Получает способ доставки."""
    method = callback.data.split(":")[1]
    if method == "pickup":
        await state.update_data(
            delivery_method="pickup",
            delivery_method_label="Самовывоз",
            address="Самовывоз из магазина",
        )
        await state.set_state(CheckoutForm.comment)
        await callback.message.edit_text(
            "Добавьте комментарий к заказу или напишите «нет».",
            reply_markup=checkout_step_keyboard(),
        )
    else:
        await state.update_data(
            delivery_method="courier",
            delivery_method_label="Доставка",
        )
        await state.set_state(CheckoutForm.address)
        await callback.message.edit_text(
            "Введите адрес доставки:",
            reply_markup=checkout_step_keyboard(),
        )
    await callback.answer()


@router.message(CheckoutForm.address)
async def checkout_address(message: Message, state: FSMContext) -> None:
    """Получает адрес доставки."""
    address = (message.text or "").strip()
    if len(address) < 5:
        await message.answer("Пожалуйста, укажите адрес чуть подробнее.")
        return

    await state.update_data(address=address)
    await state.set_state(CheckoutForm.comment)
    await message.answer(
        "Добавьте комментарий к заказу или напишите «нет».",
        reply_markup=checkout_step_keyboard(),
    )


@router.message(CheckoutForm.comment)
async def checkout_comment(message: Message, state: FSMContext) -> None:
    """Получает комментарий и показывает подтверждение."""
    comment = (message.text or "").strip() or "нет"
    if comment.lower() == "нет":
        comment = "Без комментария"

    await state.update_data(comment=comment)
    data = await state.get_data()
    cart = await get_cart(state)
    await state.set_state(CheckoutForm.confirm)
    await message.answer(
        build_order_summary(data, cart),
        reply_markup=order_confirmation_keyboard(),
    )


@router.callback_query(CheckoutForm.confirm, F.data == "order_confirm")
async def confirm_order(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot,
    db: Database,
    config: Settings,
) -> None:
    """Создаёт заказ и отправляет его администратору."""
    data = await state.get_data()
    cart = await get_cart(state)
    items, total = calculate_cart(cart)

    if not items:
        await callback.message.edit_text(
            build_cart_text({}),
            reply_markup=empty_cart_keyboard(),
        )
        await callback.answer("Корзина пуста")
        return

    order_id = await db.add_order(
        user_id=callback.from_user.id,
        username=callback.from_user.username,
        full_name=data["full_name"],
        phone=data["phone"],
        delivery_method=data["delivery_method_label"],
        address=data["address"],
        comment=data["comment"],
        total_amount=total,
        items=items,
    )

    admin_data = {
        **data,
        "user_id": callback.from_user.id,
        "username": callback.from_user.username,
        "telegram_full_name": callback.from_user.full_name,
    }
    await bot.send_message(
        config.admin_id,
        build_admin_order_text(order_id, admin_data, cart),
        reply_markup=admin_order_keyboard(order_id),
    )

    await save_cart(state, {})
    await state.clear()
    await callback.message.edit_text(
        f"<b>Заказ #{order_id} оформлен</b>\n\n"
        "Администратор проверит наличие и свяжется с вами для подтверждения.\n"
        "Статус заказа можно посмотреть в разделе «Мои заказы».",
        reply_markup=main_menu_keyboard(),
    )
    await callback.answer("Заказ оформлен")


@router.callback_query(F.data == "cancel_checkout")
async def cancel_checkout(callback: CallbackQuery, state: FSMContext) -> None:
    """Отменяет оформление, но оставляет корзину."""
    await state.set_state(None)
    cart = await get_cart(state)
    await callback.message.edit_text(
        build_cart_text(cart),
        reply_markup=cart_keyboard(cart) if cart else empty_cart_keyboard(),
    )
    await callback.answer("Оформление отменено")


@router.callback_query(F.data == "my_orders")
async def show_my_orders(callback: CallbackQuery, db: Database) -> None:
    """Показывает последние заказы пользователя."""
    orders = await db.get_user_orders(callback.from_user.id)
    if not orders:
        await callback.message.edit_text(
            "<b>У вас пока нет заказов</b>",
            reply_markup=back_to_menu_keyboard(),
        )
        await callback.answer()
        return

    lines = ["<b>Мои заказы</b>\n"]
    for order in orders:
        status = STATUS_LABELS.get(order["status"], order["status"])
        lines.append(
            f"• Заказ #{order['id']} - {order['total_amount']} ₽ - {status}"
        )
        lines.append(build_status_progress(order["status"]))
        lines.append("")
    await callback.message.edit_text(
        "\n".join(lines),
        reply_markup=back_to_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "delivery")
async def show_delivery(callback: CallbackQuery) -> None:
    """Показывает условия доставки."""
    await callback.message.edit_text(
        "<b>Доставка и самовывоз</b>\n\n"
        "Самовывоз доступен ежедневно с 10:00 до 21:00.\n"
        "Доставка рассчитывается администратором после оформления заказа.\n\n"
        "Оплата в демо-версии предполагается при получении.",
        reply_markup=back_to_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "contacts")
async def show_contacts(callback: CallbackQuery) -> None:
    """Показывает контакты магазина."""
    await callback.message.edit_text(
        "<b>Контакты</b>\n\n"
        "Телефон: +7 (999) 123-45-67\n"
        "Telegram: @cosmo_shop_example\n"
        "Адрес: г. Москва, ул. Примерная, д. 10",
        reply_markup=back_to_menu_keyboard(),
    )
    await callback.answer()


@router.message(F.text)
async def fallback_message(message: Message) -> None:
    """Подсказывает пользователю использовать меню."""
    await message.answer(
        "Пожалуйста, используйте кнопки меню ниже.",
        reply_markup=main_menu_keyboard(),
    )
