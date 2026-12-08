from pydantic import BaseModel, Field


class BookResponse(BaseModel):
    id: int
    title: str
    author: str
    price: float
    genre: str

class BookCreate(BaseModel):
    title: str = Field(min_length=1)
    author: str = Field(min_length=1)
    price: float = Field(gt=0)
    genre: str = Field(min_length=1)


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

