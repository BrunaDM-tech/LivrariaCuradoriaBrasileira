import os
import sys
from getpass import getpass
from pathlib import Path

from dotenv import load_dotenv

from ml_forecast.forecast import predict_sales
from ml_forecast.synopsis import generate_synopsis
from models.bookstore import Bookstore, to_cart_book
from modules.catalog import api as catalog
from modules.orders import api as orders
from modules.stock import api as stock

load_dotenv(Path(__file__).resolve().parent / ".env")


def load_catalog(bookstore_instance):
    for book in catalog.search_books():
        bookstore_instance.add_to_catalog(to_cart_book(book))


def after_adding_to_cart(bookstore_instance, cart):
    print("\n1. Ver carrinho e finalizar compra")
    print("2. Continuar escolhendo livros")
    print("3. Voltar ao menu")
    option = input("Escolha: ")
    if option == "1":
        view_cart(cart)
    elif option == "2":
        catalog_option(bookstore_instance, cart)
    elif option != "3":
        print("Opção inválida!")


def choose_book(displayed_books, cart, bookstore_instance):
    if not displayed_books:
        return

    choice = input("\nDeseja escolher um livro? (sim/não): ")
    if choice.lower() != "sim":
        return

    try:
        number = int(input("Digite o número do livro: "))
        book = displayed_books[number - 1]

        show_book_details(book)

        print("\n1. Adicionar ao carrinho")
        print("2. Ver catálogo novamente")
        print("3. Voltar")
        option = input("Escolha: ")

        if option == "1":
            cart.append(book)
            print(f'"{book._title}" adicionado ao carrinho!')
            after_adding_to_cart(bookstore_instance, cart)
        elif option == "2":
            catalog_option(bookstore_instance, cart)

    except (ValueError, IndexError):
        print("Número inválido!")


def show_book_details(book):
    print(f'\nÓtima escolha! "{book._title}" está disponível.')
    synopsis = generate_synopsis(book._title, book.author)
    print(f"\nSinopse:\n{synopsis}")


def filter_and_choose(bookstore_instance, cart, message, filter_method):
    while True:
        try:
            price = float(input(message))
        except ValueError:
            print("Valor inválido! Digite um número.")
            continue
        books = filter_method(price)
        if books:
            choose_book(books, cart, bookstore_instance)
            break
        choice = input("\nNenhum livro encontrado. Tentar outro valor (sim) ou voltar ao menu (menu)? ")
        if choice.lower() != "sim":
            break


def catalog_option(bookstore_instance, cart):
    bookstore_instance.list_catalog()
    choose_book(bookstore_instance._catalog, cart, bookstore_instance)


def filter_by_genre_option(bookstore_instance, cart):
    genre = input("Digite o gênero desejado: ")
    books = bookstore_instance.list_books_by_genre(genre)
    choose_book(books, cart, bookstore_instance)


def max_price_option(bookstore_instance, cart):
    filter_and_choose(bookstore_instance, cart, "Digite o preço máximo: ", bookstore_instance.filter_by_price)


def min_price_option(bookstore_instance, cart):
    filter_and_choose(bookstore_instance, cart, "Digite o preço mínimo: ", bookstore_instance.filter_by_min_price)


def view_cart_option(bookstore_instance, cart):
    view_cart(cart)


def customer_menu(bookstore_instance, cart):
    actions = {
        "1": catalog_option,
        "2": filter_by_genre_option,
        "3": max_price_option,
        "4": min_price_option,
        "5": view_cart_option,
    }

    while True:
        print("\n--- Área do Cliente ---")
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
            sys.exit()
        elif option in actions:
            actions[option](bookstore_instance, cart)
        else:
            print("Opção inválida! Digite 1, 2, 3, 4, 5, 6 ou 7.")


def register_customer():
    print("\n--- Cadastro ---")
    while True:
        name = input("Nome: ").strip()
        email = input("Email: ").strip()

        if not name or not email:
            print("Preencha nome e email.")
            continue

        if "@" not in email:
            print("Email inválido.")
            continue

        return name, email


def view_cart(cart):
    if not cart:
        print("\nSeu carrinho está vazio.")
        return
    print("\n--- Seu Carrinho ---")
    total = 0
    for i, book in enumerate(cart, start=1):
        print(f"  {i}. {book._title} — R${book._price:.2f}")
        total += book._price
    print("-" * 40)
    print(f"  Total: R${total:.2f}")
    print("-" * 40)
    print("\n1. Finalizar compra")
    print("2. Voltar")
    option = input("Escolha: ")
    if option == "1":
        print("\nFaça seu cadastro para finalizar a compra.")
        name, email = register_customer()
        checkout(cart, name, email)
    elif option == "2":
        return
    else:
        print("Opção inválida!")


def checkout(cart, name, email):
    # The order is built with today's catalog prices BEFORE the payment, so
    # the customer pays exactly what is saved, and never pays for a book
    # that left the catalog.
    lines = [(book.id, 1) for book in cart]
    try:
        order = orders.prepare_order(name, email, lines)
    except orders.UnknownBook as error:
        removed = [book for book in cart if book.id == error.book_id]
        cart[:] = [book for book in cart if book.id != error.book_id]
        title = removed[0]._title if removed else f"O livro {error.book_id}"
        print(f'\n"{title}" saiu do catálogo e foi retirado do carrinho. Nada foi cobrado.')
        return
    except orders.NotEnoughStock as error:
        # C11: checked before the payment, so nothing is charged
        print(f"\n{error}. Nada foi cobrado; ajuste o carrinho e tente de novo.")
        return

    if not confirm_price_changes(cart, order):
        print("Compra cancelada. Nada foi cobrado.")
        return

    payment(order.total.to_reais())
    # The customer, the order and its items are saved together (C13), and the
    # stock goes down in the same transaction (E5)
    try:
        orders.save_order(order)
    except orders.NotEnoughStock as error:
        # E6: someone bought the last copies between the check and now
        print(f"\n{error}: outra cliente comprou os últimos exemplares agora há pouco.")
        print("A compra não foi registrada e o pagamento será estornado.")
        return
    cart.clear()


def confirm_price_changes(cart, order):
    current_prices = {item.book_id: item.unit_price for item in order.items}
    changes = []
    for book in {book.id: book for book in cart}.values():
        new_price = current_prices[book.id]
        if orders.Money.from_reais(book._price) != new_price:
            changes.append(f"  {book._title}: de R${book._price:.2f} para R${new_price.to_reais():.2f}")
    if not changes:
        return True
    print("\nAlguns preços mudaram desde que os livros entraram no carrinho:")
    print("\n".join(changes))
    print(f"  Novo total: R${order.total.to_reais():.2f}")
    return input("Continuar com os novos preços? (sim/não): ").strip().lower() == "sim"


def payment(total):
    print("\n--- Página de Pagamento ---")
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


def verify_admin_password():
    password = getpass("Digite a senha: ")
    if password != os.getenv("ADMIN_PASSWORD"):
        print("Senha incorreta!")
        return False
    return True


def add_book_to_catalog(bookstore_instance):
    while True:
        title = input("Digite o título do livro: ").strip()
        author = input("Digite o autor do livro: ").strip()
        genre = input("Digite o gênero do livro: ").strip()
        price_text = input("Digite o preço do livro: ").strip().replace(",", ".")
        stock_text = input("Quantos exemplares há em estoque? (Enter = 0): ").strip() or "0"

        try:
            price = float(price_text)
        except ValueError:
            print("Erro: O preço deve ser um número válido.\n")
            continue

        if not stock_text.isdigit():
            print("Erro: o estoque deve ser um número inteiro, 0 ou mais.\n")
            continue
        initial_stock = int(stock_text)

        if not title or not author or not genre or price <= 0:
            print("Erro: preencha todos os campos e use um preço maior que zero.\n")
            continue

        print("\nConfira os dados:")
        print(f"  Título: {title}")
        print(f"  Autor:  {author}")
        print(f"  Gênero: {genre}")
        print(f"  Preço:  R$ {price:.2f}")
        print(f"  Estoque: {initial_stock}")

        answer = (
            input("Confirmar? (s = salvar, n = digitar de novo, c = cancelar): ")
            .strip()
            .lower()
        )

        if answer == "s":
            break
        if answer == "c":
            print("Cadastro cancelado.")
            return
        print("Vamos de novo.\n")

    book = catalog.create_book(title, author, price, genre)
    stock.start_tracking(book.id, initial_stock)  # E2
    bookstore_instance.add_to_catalog(to_cart_book(book))
    print("Livro adicionado ao catálogo com sucesso!")


def admin_menu(bookstore_instance):
    if not verify_admin_password():
        return

    actions = {
        "1": lambda: bookstore_instance.list_catalog(),
        "2": lambda: predict_sales(bookstore_instance._catalog),
        "3": lambda: add_book_to_catalog(bookstore_instance),
    }

    while True:
        print("\n--- Área do Administrador ---")
        print("1. Ver catálogo completo")
        print("2. Previsão de vendas por título")
        print("3. Adicionar livro ao catálogo")
        print("4. Voltar")
        print("5. Sair do sistema")

        option = input("Escolha: ")

        if option == "4":
            break
        elif option == "5":
            print("Até logo!")
            sys.exit()
        elif option in actions:
            actions[option]()
        else:
            print("Opção inválida! Digite 1, 2, 3, 4 ou 5.")


def bookstoreApp():
    livraria = Bookstore("Curadoria Brasileira", "Literatura Brasileira")
    cart = []
    load_catalog(livraria)

    while True:
        print("\nBem-vinda à Curadoria Brasileira!")
        print("=" * 35)
        print("1. Área do Cliente")
        print("2. Área do Administrador")
        print("3. Sair")
        option = input("Escolha: ")
        if option == "1":
            customer_menu(livraria, cart)
        elif option == "2":
            admin_menu(livraria)
        elif option == "3":
            print("Até logo!")
            break
        else:
            print("Opção inválida! Digite 1, 2 ou 3.")


if __name__ == "__main__":
    bookstoreApp()