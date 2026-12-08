from fastapi import FastAPI, HTTPException, Query

from database import (
    book_has_sales,
    find_book_by_id,
    find_order_by_id,
    insert_book,
    list_best_sellers,
    list_order_items,
    remove_book,
    search_books,
    update_book,
)
from schemas import (
    BestSellerResponse,
    BookCreate,
    BookResponse,
    OrderItemResponse,
    OrderResponse,
)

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

@app.delete(
    "/books/{book_id}",
    status_code=204,
    responses={
        404: {"description": "Livro não encontrado"},
        409: {"description": "Livro já vendido em algum pedido"},
    },
)
def delete_book_route(book_id: int):
    row = find_book_by_id(book_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Livro não encontrado")
    if book_has_sales(book_id):
        raise HTTPException(
            status_code=409,
            detail="Este livro já foi vendido e faz parte do histórico de pedidos, então não pode ser apagado",
        )
    remove_book(book_id)

@app.get("/orders/{order_id}", response_model=OrderResponse, responses={404: {"description": "Pedido não encontrado"}})
def get_order(order_id: int):
    order = find_order_by_id(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")

    order_id, order_date, customer_name = order
    items = [
        OrderItemResponse(book_id=book_id, title=title, quantity=quantity, unit_price=unit_price)
        for book_id, title, quantity, unit_price in list_order_items(order_id)
    ]
    total = sum(item.quantity * item.unit_price for item in items)

    return OrderResponse(
        id=order_id,
        date=order_date,
        customer_name=customer_name,
        items=items,
        total=round(total, 2),
    )

@app.get("/reports/best-sellers", response_model=list[BestSellerResponse])
def get_best_sellers(limit: int = Query(default=5, ge=1, le=50)):
    rows = list_best_sellers(limit)
    return [
        BestSellerResponse(
            book_id=book_id,
            title=title,
            author=author,
            quantity_sold=quantity_sold,
            total_sold=total_sold,
        )
        for book_id, title, author, quantity_sold, total_sold in rows
    ]

@app.get("/health")
def health():
    return {"status": "ok"}
