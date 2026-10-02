from database import list_books
from getpass import getpass
from models.bookstore import Bookstore
from models.catalog.book import Book
from ml_forecast.forecast import predict_sales
from ml_forecast.synopsis import generate_synopsis
from database import list_books, add_book
from database import list_books_by_genre, list_books


def load_catalog(bookstore):
    for book_id, title, author, price, genre in list_books():
        book = Book(title, price, author, genre)
        bookstore.add_to_catalog(book)
        
def after_adding_to_cart(displayed_books, cart):
    print("\n1. Ver carrinho e finalizar compra")
    print("2. Continuar escolhendo livros")
    print("3. Voltar ao menu")
    option = input("Escolha: ")
    if option == "1":
        view_cart(cart)
    elif option == "2":
        choose_book(displayed_books, cart)
    elif option != "3":
        print("Opção inválida!")

def choose_book(displayed_books, cart):
    if not displayed_books:
        return
    choice = input("\nDeseja escolher um livro? (sim/não): ")
    if choice.lower() == 'sim':
        try:
            number = int(input("Digite o número do livro: "))
            book = displayed_books[number - 1]
            print(f'\n Ótima escolha! "{book._title}" está disponível.')
            synopsis = generate_synopsis(book._title, book.author)
            print(f'\n Sinopse:\n{synopsis}')
            print("\n1. Adicionar ao carrinho")
            print("2. Ver catálogo novamente")
            print("3. Voltar")
            option = input("Escolha: ")
            if option == "1":
                cart.append(book)
                print(f' "{book._title}" adicionado ao carrinho!')
                after_adding_to_cart(displayed_books, cart)
        except (ValueError, IndexError):
            print("Número inválido!")


def filter_and_choose(bookstore, cart, message, filter_method):
    while True:
        price = float(input(message))
        books = filter_method(price)
        if books:
            choose_book(books, cart)
            break
        choice = input("\nNenhum livro encontrado. Tentar outro valor (sim) ou voltar ao menu (menu)? ")
        if choice.lower() != "sim":
            break


def catalog_option(bookstore, cart):
    bookstore.list_catalog()
    choose_book(bookstore._catalog, cart)


def filter_by_genre_option(bookstore, cart):
    genre = input("Digite o gênero desejado: ")
    books = bookstore.list_books_by_genre(genre)
    choose_book(books, cart)


def max_price_option(bookstore, cart):
    filter_and_choose(bookstore, cart, "Digite o preço máximo: ", bookstore.filter_by_price)


def min_price_option(bookstore, cart):
    filter_and_choose(bookstore, cart, "Digite o preço mínimo: ", bookstore.filter_by_min_price)


def view_cart_option(bookstore, cart):
    view_cart(cart)


def customer_menu(bookstore, cart):
    actions = {
        "1": catalog_option,
        "2": filter_by_genre_option,
        "3": max_price_option,
        "4": min_price_option,
        "5": view_cart_option,
    }

    while True:
        print("\n Área do Cliente")
        print("=" * 30)
        print("1. Ver catálogo completo")
        print("2. Filtrar por gênero")
        print("3. Filtrar por preço máximo")
        print("4. Filtrar por preço mínimo")
        print("5. Ver carrinho")
        print("6. Voltar ao menu principal")
        print("7. Sair da livraria")

        option = input("Escolha: ")

        if option == "6":
            break
        elif option == "7":
            print("Até logo!")
            exit()
        elif option in actions:
            actions[option](bookstore, cart)
        else:
            print("Opção inválida! Digite 1, 2, 3, 4, 5, 6 ou 7.")


def view_cart(cart):
    if not cart:
        print("\nSeu carrinho está vazio.")
        return
    print("\n Seu Carrinho")
    print("=" * 40)
    total = 0
    for i, book in enumerate(cart, start=1):
        print(f"  {i}. {book._title} — R${book._price:.2f}")
        total += book._price
    print("-" * 40)
    print(f"  Total: R${total:.2f}")
    print("=" * 40)
    print("\n1. Finalizar compra")
    print("2. Voltar")
    option = input("Escolha: ")
    if option == "1":
        payment(total)
    elif option == "2":
        return
    else:
        print("Opção inválida!")


def payment(total):
    print("\nPágina de Pagamento")
    print("=" * 40)
    print(f"  Total a pagar: R${total:.2f}")
    print("\nEscolha a forma de pagamento:")
    print("1. Cartão de crédito")
    print("2. PIX")
    print("3. Boleto")
    option = input("Escolha: ")
    payment_methods = {"1": "Cartão de crédito", "2": "PIX", "3": "Boleto"}
    if option in payment_methods:
        print(f"\nPagamento via {payment_methods[option]} confirmado!")
        print("Obrigada pela compra na Curadoria Brasileira!")
    else:
        print("Opção inválida!")
        return payment(total)

def admin_menu(bookstore):
    PASSWORD = "admin123"
    password = getpass("Digite a senha: ")
    if password != PASSWORD:
        print("Senha incorreta!")
        return

    while True:
        print("\n Área do Administrador")
        print("=" * 30)
        print("1. Ver catálogo completo")
        print("2. Previsão de vendas por título")
        print("3. Adicionar livro ao catálogo")
        print("4. Voltar")
        print("5. Sair do sistema")
        option = input("Escolha: ")
        if option == "1":
            bookstore.list_catalog()
        elif option == "2":
            predict_sales(bookstore._catalog)
        elif option == "3":
            title = input("Digite o título do livro: ")
            author = input("Digite o autor do livro: ")
            genre = input("Digite o gênero do livro: ")
            price = float(input("Digite o preço do livro: "))
            book = Book(title, price, author, genre)
            bookstore.add_to_catalog(book)
            add_book(title, author, price, genre)
            print("Livro adicionado ao catálogo!")

        elif option == '4':
            break
        elif option == "5":
            print("Até logo!")
            exit()
        else:
            print("Opção inválida! Digite 1, 2, 3, 4 ou 5.")

def BookstoreApp():
    bookstore = Bookstore("Curadoria Brasileira", "Literatura Brasileira")
    cart = []
    load_catalog(bookstore)

    while True:
        print("\nBem-vinda à Curadoria Brasileira!")
        print("=" * 30)
        print("1. Área do Cliente")
        print("2. Área do Administrador")
        print("3. Sair")
        option = input("Escolha: ")
        if option == "1":
            customer_menu(bookstore, cart)
        elif option == "2":
            admin_menu(bookstore)
        elif option == "3":
            print("Até logo!")
            break
        else:
            print("Opção inválida! Digite 1, 2 ou 3.")


if __name__ == '__main__':
    BookstoreApp()