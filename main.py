import os
import secrets
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Response, Security
from fastapi.responses import FileResponse
from fastapi.security import APIKeyHeader
from fastapi.staticfiles import StaticFiles

from database import list_best_sellers
from ml_forecast.forecast import forecast_title
from ml_forecast.synopsis import UNAVAILABLE, generate_synopsis
from modules.catalog import api as catalog
from modules.orders import api as orders
from modules.stock import api as stock
from schemas import (
    BestSellerResponse,
    BookCreate,
    BookFields,
    BookResponse,
    OrderCreate,
    OrderItemResponse,
    OrderResponse,
    RestockRequest,
    SalesForecastResponse,
    StockResponse,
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


BOOK_NOT_FOUND = "Livro não encontrado"


def to_book_response(book: catalog.Book, item: stock.StockItem) -> BookResponse:
    # The book comes from the catalog and the quantity from the stock: two
    # modules, joined here for the client (E10)
    return BookResponse(
        id=book.id,
        title=book.title,
        author=book.author,
        price=book.price,
        genre=book.genre,
        stock=item.quantity,
        available=item.available,
    )


def with_stock(books: list[catalog.Book]) -> list[BookResponse]:
    items = stock.stock_for([book.id for book in books])
    return [to_book_response(book, items[book.id]) for book in books]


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
    try:
        books = catalog.search_books(
            genre=genre, title=title, min_price=min_price, max_price=max_price
        )
    except catalog.InvalidPriceRange:
        raise HTTPException(
            status_code=400,
            detail="O preço mínimo não pode ser maior que o máximo",
        )
    return with_stock(books)

@app.get("/books/{book_id}", response_model=BookResponse, responses={404: {"description": "Livro não encontrado"}})
def get_book(book_id: int):
    try:
        return with_stock([catalog.get_book(book_id)])[0]
    except catalog.BookNotFound:
        raise HTTPException(status_code=404, detail=BOOK_NOT_FOUND)

@app.post(
    "/books",
    status_code=201,
    response_model=BookResponse,
    dependencies=[Depends(require_admin_key)],
    responses=ADMIN_RESPONSES,
)
def create_book(book: BookCreate):
    # Two modules, so the route coordinates them, as in delete_book_route
    created = catalog.create_book(book.title, book.author, book.price, book.genre)
    item = stock.start_tracking(created.id, book.stock)  # E2
    return to_book_response(created, item)

@app.put(
    "/books/{book_id}",
    response_model=BookResponse,
    dependencies=[Depends(require_admin_key)],
    responses={404: {"description": "Livro não encontrado"}, **ADMIN_RESPONSES},
)
def update_book_route(book_id: int, book: BookFields):
    try:
        updated = catalog.update_book(book_id, book.title, book.author, book.price, book.genre)
    except catalog.BookNotFound:
        raise HTTPException(status_code=404, detail=BOOK_NOT_FOUND)
    return with_stock([updated])[0]


@app.post(
    "/stock/{book_id}/restock",
    response_model=StockResponse,
    dependencies=[Depends(require_admin_key)],
    responses={404: {"description": "Livro não encontrado"}, **ADMIN_RESPONSES},
)
def restock_book(book_id: int, body: RestockRequest):
    """Repõe exemplares de um livro (E8). Um livro esgotado volta a ser vendido (E9)."""
    try:
        catalog.get_book(book_id)
    except catalog.BookNotFound:
        raise HTTPException(status_code=404, detail=BOOK_NOT_FOUND)
    try:
        item = stock.restock(book_id, body.quantity)
    except stock.InvalidRestock as error:
        raise HTTPException(status_code=422, detail=str(error))
    return StockResponse(book_id=item.book_id, quantity=item.quantity, available=item.available)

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
    # This rule involves two modules, so the route coordinates them: the orders
    # module may depend on the catalog, but the catalog never depends on orders.
    try:
        catalog.get_book(book_id)
    except catalog.BookNotFound:
        raise HTTPException(status_code=404, detail=BOOK_NOT_FOUND)
    if orders.book_has_sales(book_id):
        raise HTTPException(
            status_code=409,
            detail="Este livro já foi vendido e faz parte do histórico de pedidos, então não pode ser apagado",
        )
    catalog.remove_book(book_id)

def to_order_response(order: orders.Order) -> OrderResponse:
    return OrderResponse(
        id=order.id,
        date=order.date,
        customer_name=order.customer_name,
        items=[
            OrderItemResponse(
                book_id=item.book_id,
                title=item.title,
                quantity=item.quantity,
                unit_price=item.unit_price.to_reais(),
            )
            for item in order.items
        ],
        total=order.total.to_reais(),
    )


@app.get(
    "/orders/{order_id}",
    response_model=OrderResponse,
    dependencies=[Depends(require_admin_key)],
    responses={404: {"description": "Pedido não encontrado"}, **ADMIN_RESPONSES},
)
def get_order(order_id: int):
    order = orders.get_order(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    return to_order_response(order)


@app.post(
    "/orders",
    status_code=201,
    response_model=OrderResponse,
    responses={
        404: {"description": "Livro não encontrado"},
        409: {"description": "Estoque insuficiente"},
        422: {"description": "Dados inválidos, ou chave de idempotência já usada com outro pedido"},
    },
)
def create_order(
    order: OrderCreate,
    response: Response,
    idempotency_key: str | None = Header(
        default=None,
        min_length=1,
        max_length=255,
        description=(
            "Opcional. Um valor único por compra (por exemplo, um UUID). Se o mesmo pedido "
            "for enviado de novo com a mesma chave, a resposta é o pedido já feito, sem "
            "gravar nada de novo."
        ),
    ),
):
    lines = [(item.book_id, item.quantity) for item in order.items]
    try:
        if idempotency_key is None:
            # C19: without a key, as before
            placed = orders.place_order(order.customer_name, order.customer_email, lines)
        else:
            placed, replayed = orders.place_order_once(
                order.customer_name, order.customer_email, lines, idempotency_key
            )
            if replayed:
                # C15: same answer as the first time, flagged as a repeat
                response.headers["Idempotent-Replayed"] = "true"
    except orders.UnknownBook as error:
        raise HTTPException(status_code=404, detail=f"Livro {error.book_id} não encontrado")
    except orders.InvalidOrder as error:
        raise HTTPException(status_code=422, detail=str(error))
    except orders.NotEnoughStock as error:
        # C11, E4, E6
        raise HTTPException(status_code=409, detail=str(error))
    except orders.IdempotencyKeyReused:
        # C16
        raise HTTPException(
            status_code=422,
            detail="Esta chave de idempotência já foi usada com outro pedido",
        )
    return to_order_response(placed)


# Each synopsis is a paid call to the Anthropic API, so a book is generated only once
synopsis_cache: dict[int, str] = {}


@app.get(
    "/books/{book_id}/synopsis",
    response_model=SynopsisResponse,
    responses={404: {"description": "Livro não encontrado"}},
)
def get_synopsis(book_id: int):
    try:
        book = catalog.get_book(book_id)
    except catalog.BookNotFound:
        raise HTTPException(status_code=404, detail=BOOK_NOT_FOUND)

    if book_id not in synopsis_cache:
        synopsis = generate_synopsis(book.title, book.author)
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
    for book in catalog.search_books():
        history, prediction = forecast_title(book.title)
        forecast.append(
            SalesForecastResponse(
                book_id=book.id,
                title=book.title,
                author=book.author,
                history=history,
                predicted_sales=prediction,
            )
        )
    forecast.sort(key=lambda book: book.predicted_sales, reverse=True)
    return forecast


@app.get("/health")
def health():
    return {"status": "ok"}
