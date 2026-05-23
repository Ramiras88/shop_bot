from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Category:
    id: str
    title: str


@dataclass(slots=True)
class Product:
    id: int
    category_id: str
    title: str
    description: str
    price: int


@dataclass(slots=True)
class ProductSet:
    id: str
    title: str
    description: str
    product_ids: list[int]


CATEGORIES: list[Category] = [
    Category(id="face", title="Уход для лица"),
    Category(id="hair", title="Уход для волос"),
    Category(id="body", title="Уход для тела"),
]


PRODUCT_SETS: list[ProductSet] = [
    ProductSet(
        id="face_start",
        title="Базовый уход для лица",
        description="Пенка, сыворотка и крем для аккуратного ежедневного ухода.",
        product_ids=[1, 2, 3],
    ),
    ProductSet(
        id="hair_restore",
        title="Восстановление волос",
        description="Шампунь, маска и несмываемый уход для мягкости и блеска.",
        product_ids=[4, 5, 6],
    ),
    ProductSet(
        id="gift_care",
        title="Подарочный уход",
        description="Небольшой универсальный набор для приятного подарка.",
        product_ids=[2, 7, 8],
    ),
]


PRODUCTS: list[Product] = [
    Product(
        id=1,
        category_id="face",
        title="Очищающая пенка Soft Clean",
        description="Мягкое очищение для ежедневного ухода без ощущения стянутости.",
        price=890,
    ),
    Product(
        id=2,
        category_id="face",
        title="Сыворотка Glow Serum",
        description="Лёгкая сыворотка для сияния кожи и ровного тона.",
        price=1590,
    ),
    Product(
        id=3,
        category_id="face",
        title="Крем Daily Balance",
        description="Базовое увлажнение для нормальной и комбинированной кожи.",
        price=1290,
    ),
    Product(
        id=4,
        category_id="hair",
        title="Шампунь Silk Hair",
        description="Бережное очищение и гладкость волос после первого применения.",
        price=990,
    ),
    Product(
        id=5,
        category_id="hair",
        title="Маска Restore Pro",
        description="Питательная маска для сухих и повреждённых волос.",
        price=1490,
    ),
    Product(
        id=6,
        category_id="hair",
        title="Несмываемый уход Shine Drop",
        description="Финишный уход для блеска, мягкости и защиты кончиков.",
        price=1190,
    ),
    Product(
        id=7,
        category_id="body",
        title="Крем для тела Velvet Skin",
        description="Плотный крем для питания кожи после душа.",
        price=1090,
    ),
    Product(
        id=8,
        category_id="body",
        title="Скраб Sugar Polish",
        description="Деликатное обновление кожи с мягким ароматом.",
        price=950,
    ),
]


def get_category(category_id: str) -> Category | None:
    """Возвращает категорию по ID."""
    return next((category for category in CATEGORIES if category.id == category_id), None)


def get_product(product_id: int) -> Product | None:
    """Возвращает товар по ID."""
    return next((product for product in PRODUCTS if product.id == product_id), None)


def get_product_set(set_id: str) -> ProductSet | None:
    """Возвращает готовый набор по ID."""
    return next((product_set for product_set in PRODUCT_SETS if product_set.id == set_id), None)


def get_products_by_category(category_id: str) -> list[Product]:
    """Возвращает товары выбранной категории."""
    return [product for product in PRODUCTS if product.category_id == category_id]


def calculate_product_set_total(product_set: ProductSet) -> int:
    """Считает стоимость готового набора."""
    return sum(
        product.price
        for product_id in product_set.product_ids
        if (product := get_product(product_id)) is not None
    )
