import os
import secrets
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Security
from fastapi.responses import FileResponse
from fastapi.security import APIKeyHeader
from fastapi.staticfiles import StaticFiles

from database import (
    add_customer,
    add_order,
    book_has_sales,
    find_book_by_id,
    find_order_by_id,
    insert_book,
    list_best_sellers,
    list_books,
    list_order_items,
    remove_book,
    search_books,
    update_book,
)
from ml_forecast.forecast import forecast_title
from ml_forecast.synopsis import UNAVAILABLE, generate_synopsis
from models.catalog.book import Book
from schemas import (
    BestSellerResponse,
    BookCreate,
    BookResponse,
    OrderCreate,
    OrderItemResponse,
    OrderResponse,
    SalesForecastResponse,
    SynopsisResponse,
)

SITE_DIR = Path(__file__).resolve().parent / "site"

app = FastAPI(title="Livraria Curadoria Brasileira")
app.mount("/site", StaticFiles(directory=SITE_DIR), name="site")

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

ADMIN_RESPONSES = {
    401: {"description": "Chave de admin ausente ou inválida"},
    503: {"description": "Chave de admin não configurada no servidor"},
}


def require_admin_key(api_key: str | None = Security(api_key_header)):
    expected_key = os.environ.get("ADMIN_API_KEY")
    if not expected_key:
        raise HTTPException(status_code=503, detail="Chave de admin não configurada no servidor")
    if api_key is None or not secrets.compare_digest(api_key.encode(), expected_key.encode()):
        raise HTTPException(status_code=401, detail="Chave de admin ausente ou inválida")


def to_book_response(row: tuple) -> BookResponse:
    book_id, title, author, price, genre = row
    return BookResponse(id=book_id, title=title, author=author, price=price, genre=genre)


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(SITE_DIR / "index.html")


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

@app.post(
    "/books",
    status_code=201,
    response_model=BookResponse,
    dependencies=[Depends(require_admin_key)],
    responses=ADMIN_RESPONSES,
)
def create_book(book: BookCreate):
    title = book.title
    author = book.author
    price = book.price
    genre = book.genre
    row = insert_book(title, author, price, genre)
    return to_book_response(row)

@app.put(
    "/books/{book_id}",
    response_model=BookResponse,
    dependencies=[Depends(require_admin_key)],
    responses={404: {"description": "Livro não encontrado"}, **ADMIN_RESPONSES},
)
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
    dependencies=[Depends(require_admin_key)],
    responses={
        404: {"description": "Livro não encontrado"},
        409: {"description": "Livro já vendido em algum pedido"},
        **ADMIN_RESPONSES,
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

def build_order_response(order_id: int) -> OrderResponse | None:
    order = find_order_by_id(order_id)
    if order is None:
        return None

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


@app.get(
    "/orders/{order_id}",
    response_model=OrderResponse,
    dependencies=[Depends(require_admin_key)],
    responses={404: {"description": "Pedido não encontrado"}, **ADMIN_RESPONSES},
)
def get_order(order_id: int):
    order = build_order_response(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    return order


@app.post(
    "/orders",
    status_code=201,
    response_model=OrderResponse,
    responses={404: {"description": "Livro não encontrado"}},
)
def create_order(order: OrderCreate):
    # Prices come from the database, never from the request, so nobody can pay less
    cart = []
    for item in order.items:
        row = find_book_by_id(item.book_id)
        if row is None:
            raise HTTPException(status_code=404, detail=f"Livro {item.book_id} não encontrado")
        book_id, title, author, price, genre = row
        cart.extend(Book(title, float(price), author, genre, book_id) for _ in range(item.quantity))

    customer_id = add_customer(order.customer_name, order.customer_email)
    order_id = add_order(customer_id, cart)
    return build_order_response(order_id)


# Each synopsis is a paid call to the Anthropic API, so a book is generated only once
synopsis_cache: dict[int, str] = {}


@app.get(
    "/books/{book_id}/synopsis",
    response_model=SynopsisResponse,
    responses={404: {"description": "Livro não encontrado"}},
)
def get_synopsis(book_id: int):
    row = find_book_by_id(book_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Livro não encontrado")

    if book_id not in synopsis_cache:
        _, title, author, _, _ = row
        synopsis = generate_synopsis(title, author)
        if synopsis == UNAVAILABLE:
            return SynopsisResponse(book_id=book_id, synopsis=synopsis)
        synopsis_cache[book_id] = synopsis

    return SynopsisResponse(book_id=book_id, synopsis=synopsis_cache[book_id])


@app.get(
    "/reports/best-sellers",
    response_model=list[BestSellerResponse],
    dependencies=[Depends(require_admin_key)],
    responses=ADMIN_RESPONSES,
)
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

@app.get(
    "/reports/sales-forecast",
    response_model=list[SalesForecastResponse],
    dependencies=[Depends(require_admin_key)],
    responses=ADMIN_RESPONSES,
)
def get_sales_forecast():
    """Previsão de vendas do próximo mês. O histórico é simulado, como no terminal."""
    forecast = []
    for book_id, title, author, _, _ in list_books():
        history, prediction = forecast_title(title)
        forecast.append(
            SalesForecastResponse(
                book_id=book_id,
                title=title,
                author=author,
                history=history,
                predicted_sales=prediction,
            )
        )
    forecast.sort(key=lambda book: book.predicted_sales, reverse=True)
    return forecast


@app.get("/health")
def health():
    return {"status": "ok"}
