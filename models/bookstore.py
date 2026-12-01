from database import (
    list_books_by_genre,
    list_books_by_max_price,
    list_books_by_min_price,
)
from models.catalog.book import Book


class Bookstore:
    def __init__(self, name, category):
        self.name = name
        self._category = category
        self._catalog = []

    def add_to_catalog(self, book):
        self._catalog.append(book)

    def list_catalog(self):
        print(f'\n Catálogo - {self.name}')
        print('=' * 50)
        for i, book in enumerate(self._catalog, start=1):
            print(f'  {i}. Título:  {book._title}')
            print(f'     Autor:   {book.author}')
            print(f'     Gênero:  {book.genre}')
            print(f'     Preço:   R${book._price:.2f}')
            print('-' * 50)

    def list_books_by_genre(self, genre):
        print(f'\nLivros do gênero {genre}:')
        print('=' * 50)
        rows = list_books_by_genre(genre)
        found = []
        if not rows:
            print(f'Nenhum livro encontrado no gênero "{genre}".')
            return found
        for i, (book_id, title, author, price, genre_db) in enumerate(rows, start=1):
            book = Book(title, price, author, genre_db)
            print(f'  {i}. Título: {book._title}')
            print(f'     Autor:  {book.author}')
            print(f'     Preço:  R${book._price:.2f}')
            print('-' * 50)
            found.append(book)
        return found

    def filter_by_price(self, max_price):
        print(f'\nLivros até R${max_price:.2f}:')
        print('=' * 50)
        rows = list_books_by_max_price(max_price)
        found = []
        if not rows:
            print(f'Nenhum livro encontrado até R${max_price:.2f}.')
            return found
        for i, (book_id, title, author, price, genre) in enumerate(rows, start=1):
            book = Book(title, price, author, genre)
            print(f'  {i}. Título: {book._title}')
            print(f'     Autor:  {book.author}')
            print(f'     Preço:  R${book._price:.2f}')
            print('-' * 50)
            found.append(book)
        return found

    def filter_by_min_price(self, min_price):
        print(f'\nLivros a partir de R${min_price:.2f}:')
        print('=' * 50)
        rows = list_books_by_min_price(min_price)
        found = []
        if not rows:
            print(f'Nenhum livro encontrado a partir de R${min_price:.2f}.')
            return found
        for i, (book_id, title, author, price, genre) in enumerate(rows, start=1):
            book = Book(title, price, author, genre)
            print(f'  {i}. Título: {book._title}')
            print(f'     Autor:  {book.author}')
            print(f'     Preço:  R${book._price:.2f}')
            print('-' * 50)
            found.append(book)
        return found