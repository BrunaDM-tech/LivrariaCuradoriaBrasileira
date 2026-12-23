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

    @property
    def subtotal(self) -> Money:
        return self.unit_price * self.quantity


@dataclass(frozen=True)
class Order:
    """The order aggregate: an order that exists is always valid.

    Use Order.new to place an order. The constructor is also used to read
    saved orders back, so it does not merge repeated books: orders saved
    before step 3 have one line per copy.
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

    @property
    def total(self) -> Money:
        # C8: the sum of price times quantity of each item
        return sum((item.subtotal for item in self.items), ZERO)
