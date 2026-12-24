from pydantic import BaseModel, ConfigDict, Field, field_validator


class BookResponse(BaseModel):
    id: int
    title: str
    author: str
    price: float
    genre: str
    stock: int  # E10: copies left
    available: bool  # E7: false when sold out


class BookFields(BaseModel):
    """What the admin edits in a book (PUT /books/{id})."""

    title: str = Field(min_length=1)
    author: str = Field(min_length=1)
    price: float = Field(gt=0)
    genre: str = Field(min_length=1)


class BookCreate(BookFields):
    # E2: a new book starts with the copies the admin gives, or 0
    stock: int = Field(default=0, ge=0)


class RestockRequest(BaseModel):
    # E8: a restock adds more than 0 copies
    quantity: int = Field(gt=0)


class StockResponse(BaseModel):
    book_id: int
    quantity: int
    available: bool


class OrderItemResponse(BaseModel):
    book_id: int
    title: str
    quantity: int
    unit_price: float


class OrderResponse(BaseModel):
    id: int
    date: str
    customer_name: str
    items: list[OrderItemResponse]
    total: float


class BestSellerResponse(BaseModel):
    book_id: int
    title: str
    author: str
    quantity_sold: int
    total_sold: float



class OrderItemCreate(BaseModel):
    book_id: int
    quantity: int = Field(default=1, ge=1)


class OrderCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    customer_name: str = Field(min_length=1)
    customer_email: str = Field(min_length=1)
    items: list[OrderItemCreate] = Field(min_length=1)

    # Same check as the terminal app: an email needs an @
    @field_validator("customer_email")
    @classmethod
    def email_has_at(cls, email: str) -> str:
        if "@" not in email:
            raise ValueError("Email inválido")
        return email


class SynopsisResponse(BaseModel):
    book_id: int
    synopsis: str


class SalesForecastResponse(BaseModel):
    book_id: int
    title: str
    author: str
    history: list[int]
    predicted_sales: int
