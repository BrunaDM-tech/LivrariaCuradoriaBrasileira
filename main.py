from fastapi import FastAPI, HTTPException

from database import (
    find_book_by_id,
    insert_book,
    remove_book,
    search_books,
    update_book,
)
from schemas import BookCreate, BookResponse

app = FastAPI(title="Livraria Curadoria Brasileira")


def to_book_response(row: tuple) -> BookResponse:
    book_id, title, author, price, genre = row
    return BookResponse(id=book_id, title=title, author=author, price=price, genre=genre)


@app.get("/books", response_model=list[BookResponse])
def get_books(
    genre: str | None = None,
    title: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(
            status_code=400,
            detail="O preço mínimo não pode ser maior que o máximo",
        )

    rows = search_books(genre=genre, title=title, min_price=min_price, max_price=max_price)
    return [to_book_response(row) for row in rows]

@app.get("/books/{book_id}", response_model=BookResponse, responses={404: {"description": "Livro não encontrado"}})
def get_book(book_id: int):
    row = find_book_by_id(book_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Livro não encontrado")
    return to_book_response(row)

@app.post("/books", status_code=201, response_model=BookResponse)
def create_book(book: BookCreate):
    title = book.title
    author = book.author
    price = book.price
    genre = book.genre
    row = insert_book(title, author, price, genre)
    return to_book_response(row)

@app.put("/books/{book_id}", response_model=BookResponse)
def update_book_route(book_id: int, book: BookCreate):
    row = find_book_by_id(book_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Livro não encontrado")
    title = book.title
    author = book.author
    price = book.price
    genre = book.genre
    updated_row = update_book(book_id, title, author, price, genre)
    return to_book_response(updated_row)

@app.delete("/books/{book_id}", status_code=204)
def delete_book_route(book_id: int):
    row = find_book_by_id(book_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Livro não encontrado")
    remove_book(book_id)

@app.get("/health")
def health():
    return {"status": "ok"}
