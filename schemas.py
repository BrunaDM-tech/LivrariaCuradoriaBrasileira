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

