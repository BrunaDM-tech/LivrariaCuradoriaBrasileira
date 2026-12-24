"""The order and its rules, with no database or web code.

The rule codes (C2, C3, ...) refer to specs/pedidos/checkout.md.
"""

from dataclasses import dataclass, replace
from decimal import ROUND_HALF_UP, Decimal


class InvalidOrder(Exception):
    """The order breaks a checkout rule."""


class UnknownBook(Exception):
    """The order has a book that is not in the catalog (C4)."""

    def __init__(self, book_id: int):
        super().__init__(f"Book {book_id} not found")
        self.book_id = book_id


class NotEnoughStock(Exception):
    """A book in the order does not have enough copies (C11).

    The stock module knows only the book id; the order knows the title, so
    the message the customer sees is written here.
    """

    def __init__(self, book_id: int, title: str):
        super().__init__(f"Estoque insuficiente para {title}")
        self.book_id = book_id
        self.title = title


@dataclass(frozen=True)
class Money:
    """An amount in reais, stored as whole cents so sums are exact."""

    cents: int

    def __post_init__(self):
        if not isinstance(self.cents, int):
            raise TypeError("Money is stored in whole cents")
        if self.cents < 0:
            raise ValueError("Money cannot be negative")

    @classmethod
    def from_reais(cls, amount: float | Decimal | str) -> "Money":
        # Through str, so 34.9 becomes exactly 34.90 and not 34.899999...
        reais = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return cls(int(reais * 100))

    def to_decimal(self) -> Decimal:
        return Decimal(self.cents) / 100

    def to_reais(self) -> float:
        return self.cents / 100

    def __add__(self, other: "Money") -> "Money":
        return Money(self.cents + other.cents)

    def __mul__(self, quantity: int) -> "Money":
        return Money(self.cents * quantity)


ZERO = Money(0)


def _without_checks(cls, **fields):
    # Builds a frozen dataclass without running __post_init__. Used only to
    # read saved data back: the rules apply when an order is placed, and an
    # old row that breaks one must still be readable.
    instance = object.__new__(cls)
    for name, value in fields.items():
        object.__setattr__(instance, name, value)
    return instance


@dataclass(frozen=True)
class OrderItem:
    """A book in the order, with the price of the day it was bought (C7)."""

    book_id: int
    title: str
    unit_price: Money
    quantity: int

    def __post_init__(self):
        if self.quantity < 1:
            raise InvalidOrder("A quantidade de cada livro precisa ser pelo menos 1")  # C3

    @classmethod
    def from_saved(cls, book_id: int, title: str, unit_price: Money, quantity: int) -> "OrderItem":
        """An item read from the database, as it was saved."""
        return _without_checks(cls, book_id=book_id, title=title, unit_price=unit_price, quantity=quantity)

    @property
    def subtotal(self) -> Money:
        return self.unit_price * self.quantity


@dataclass(frozen=True)
class Order:
    """The order aggregate: an order that exists is always valid.

    Use Order.new to place an order and Order.from_saved to read one back.
    from_saved does not merge repeated books (orders saved before step 3
    have one line per copy) and does not check the rules again, so an old
    order that breaks one is still shown instead of failing.
    """

    customer_name: str
    customer_email: str
    items: tuple[OrderItem, ...]
    id: int | None = None
    date: str | None = None

    def __post_init__(self):
        if not self.customer_name.strip():
            raise InvalidOrder("O nome não pode ficar em branco")  # C5
        if "@" not in self.customer_email:
            raise InvalidOrder("Email inválido")  # C6
        if not self.items:
            raise InvalidOrder("O pedido precisa ter pelo menos 1 livro")  # C2

    @classmethod
    def new(cls, customer_name: str, customer_email: str, items: list[OrderItem]) -> "Order":
        """A new order, with each book on one line and the quantities added up (C14)."""
        merged: dict[int, OrderItem] = {}
        for item in items:
            if item.book_id in merged:
                current = merged[item.book_id]
                merged[item.book_id] = replace(current, quantity=current.quantity + item.quantity)
            else:
                merged[item.book_id] = item
        return cls(customer_name.strip(), customer_email.strip(), tuple(merged.values()))

    @classmethod
    def from_saved(
        cls, customer_name: str, customer_email: str, items: tuple[OrderItem, ...], id: int, date: str
    ) -> "Order":
        """An order read from the database, as it was saved."""
        return _without_checks(
            cls, customer_name=customer_name, customer_email=customer_email, items=items, id=id, date=date
        )

    @property
    def total(self) -> Money:
        # C8: the sum of price times quantity of each item
        return sum((item.subtotal for item in self.items), ZERO)
