import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

API_URL = os.environ.get("API_URL", "https://livrariacuradoriabrasileira.onrender.com")
ADMIN_API_KEY = os.environ.get("ADMIN_API_KEY")

BOOKS = [
    {"title": "Dom Casmurro", "author": "Machado de Assis", "price": 34.90, "genre": "Romance"},
    {"title": "Memórias Póstumas de Brás Cubas", "author": "Machado de Assis", "price": 36.90, "genre": "Romance"},
    {"title": "Iracema", "author": "José de Alencar", "price": 24.90, "genre": "Romance"},
    {"title": "O Cortiço", "author": "Aluísio Azevedo", "price": 32.90, "genre": "Romance"},
    {"title": "Triste Fim de Policarpo Quaresma", "author": "Lima Barreto", "price": 29.90, "genre": "Romance"},
    {"title": "Macunaíma", "author": "Mário de Andrade", "price": 38.90, "genre": "Romance"},
    {"title": "Capitães da Areia", "author": "Jorge Amado", "price": 42.90, "genre": "Romance"},
    {"title": "O Tempo e o Vento: O Continente", "author": "Erico Verissimo", "price": 69.90, "genre": "Romance"},
    {"title": "Vidas Secas", "author": "Graciliano Ramos", "price": 39.90, "genre": "Romance Regional"},
    {"title": "O Quinze", "author": "Rachel de Queiroz", "price": 35.90, "genre": "Romance Regional"},
    {"title": "Torto Arado", "author": "Itamar Vieira Junior", "price": 59.90, "genre": "Romance Contemporâneo"},
    {"title": "Um Defeito de Cor", "author": "Ana Maria Gonçalves", "price": 99.90, "genre": "Romance Contemporâneo"},
    {"title": "O Avesso da Pele", "author": "Jeferson Tenório", "price": 64.90, "genre": "Romance Contemporâneo"},
    {"title": "Laços de Família", "author": "Clarice Lispector", "price": 42.90, "genre": "Contos"},
    {"title": "Olhos d'Água", "author": "Conceição Evaristo", "price": 44.90, "genre": "Contos"},
    {"title": "Sentimento do Mundo", "author": "Carlos Drummond de Andrade", "price": 44.90, "genre": "Poesia"},
    {"title": "Morte e Vida Severina", "author": "João Cabral de Melo Neto", "price": 29.90, "genre": "Poesia"},
    {"title": "O Auto da Compadecida", "author": "Ariano Suassuna", "price": 36.90, "genre": "Teatro"},
    {"title": "Quarto de Despejo", "author": "Carolina Maria de Jesus", "price": 39.90, "genre": "Diário"},
    {"title": "Ainda Estou Aqui", "author": "Marcelo Rubens Paiva", "price": 54.90, "genre": "Memórias"},
]


def call_api(method, path, body=None, key=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(f"{API_URL}{path}", data=data, method=method)
    request.add_header("Content-Type", "application/json")
    if key:
        request.add_header("X-API-Key", key)
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return response.status, json.loads(response.read() or "null")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or "null")


def main():
    if not ADMIN_API_KEY:
        sys.exit("ADMIN_API_KEY não encontrada no .env")

    print(f"API: {API_URL}")
    status, existing_books = call_api("GET", "/books")
    if status != 200:
        sys.exit(f"Não consegui listar os livros (HTTP {status})")

    existing_titles = {book["title"].lower() for book in existing_books}
    created = skipped = failed = 0

    for book in BOOKS:
        if book["title"].lower() in existing_titles:
            print(f"  já existe   {book['title']}")
            skipped += 1
            continue

        status, answer = call_api("POST", "/books", body=book, key=ADMIN_API_KEY)
        if status == 201:
            print(f"  criado      {book['title']} (id {answer['id']})")
            created += 1
        else:
            print(f"  ERRO {status}    {book['title']}: {answer}")
            failed += 1
            if status in (401, 503):
                sys.exit("Parei: a chave foi recusada pelo servidor.")

    print(f"\nCriados: {created} · Já existiam: {skipped} · Erros: {failed}")


if __name__ == "__main__":
    main()
