
from database import listar_livros
from modelos.livraria import Livraria
from modelos.catalogo.livro import Livro
from ml_previsao.previsao import prever_vendas
from ml_previsao.sinopse import gerar_sinopse
from database import listar_livros, adicionar_livro
from database import listar_livros_por_genero, listar_livros_por_preco_maximo, listar_livros_por_preco_minimo

def carregar_catalogo(livraria):
    for id, titulo, autor, preco, genero in listar_livros():
        livro = Livro(titulo, preco, autor, genero)
        livraria.adicionar_no_catalogo(livro)
        
def escolher_livro(livros_exibidos, carrinho):
    if not livros_exibidos:
        return
    escolher = input("\nDeseja escolher um livro? (sim/não): ")
    if escolher.lower() == 'sim':
        try:
            numero = int(input("Digite o número do livro: "))
            livro = livros_exibidos[numero - 1]
            print(f'\n Ótima escolha! "{livro._titulo}" está disponível.')
            sinopse = gerar_sinopse(livro._titulo, livro.autor)
            print(f'\n Sinopse:\n{sinopse}')
            print("\n1. Adicionar ao carrinho")
            print("2. Ver catálogo novamente")
            print("3. Voltar")
            opcao = input("Escolha: ")
            if opcao == "1":
                carrinho.append(livro)
                print(f' "{livro._titulo}" adicionado ao carrinho!')
        except (ValueError, IndexError):
            print("Número inválido!")

def menu_cliente(livraria, carrinho):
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

        opcao = input("Escolha: ")

        if opcao == "1":
            livraria.listar_catalogo()
            escolher_livro(livraria._catalogo, carrinho)
        elif opcao == "2":
            genero = input("Digite o gênero desejado: ")
            livros = livraria.listar_livros_por_genero(genero)
            escolher_livro(livros, carrinho)
        elif opcao == "3":
            while True:
                preco = float(input("Digite o preço máximo: "))
                livros = livraria.filtrar_por_preco(preco)
                if livros:
                    escolher_livro(livros, carrinho)
                    break
                escolha = input("\nNenhum livro encontrado. Tentar outro valor (sim) ou voltar ao menu (menu)? ")
                if escolha.lower() != "sim":
                    break
        elif opcao == "4":
            while True:
                preco = float(input("Digite o preço mínimo: "))
                livros = livraria.filtrar_por_preco_minimo(preco)
                if livros:
                    escolher_livro(livros, carrinho)
                    break
                escolha = input("\nNenhum livro encontrado. Tentar outro valor (sim) ou voltar ao menu (menu)? ")
                if escolha.lower() != "sim":
                    break
        elif opcao == "5":
            ver_carrinho(carrinho)
        elif opcao == "6":
            break
        elif opcao == "7":
            print("Até logo!")
            exit()
        else:
            print("Opção inválida! Digite 1, 2, 3, 4, 5, 6 ou 7.")

def ver_carrinho(carrinho):
    if not carrinho:
        print("\nSeu carrinho está vazio.")
        return
    print("\n Seu Carrinho")
    print("=" * 40)
    total = 0
    for i, livro in enumerate(carrinho, start=1):
        print(f"  {i}. {livro._titulo} — R${livro._preco:.2f}")
        total += livro._preco
    print("-" * 40)
    print(f"  Total: R${total:.2f}")
    print("=" * 40)
    print("\n1. Finalizar compra")
    print("2. Voltar")
    opcao = input("Escolha: ")
    if opcao == "1":
        pagamento(total)
    elif opcao == "2":
        return
    else:
        print("Opção inválida!")
  
def pagamento(total):
    print("\nPágina de Pagamento")
    print("=" * 40)
    print(f"  Total a pagar: R${total:.2f}")
    print("\nEscolha a forma de pagamento:")
    print("1. Cartão de crédito")
    print("2. PIX")
    print("3. Boleto")
    opcao = input("Escolha: ")
    formas = {"1": "Cartão de crédito", "2": "PIX", "3": "Boleto"}
    if opcao in formas:
        print(f"\nPagamento via {formas[opcao]} confirmado!")
        print("Obrigada pela compra na Curadoria Brasileira!")
    else:
        print("Opção inválida!")
        return pagamento(total)

def menu_administrador(livraria):
    SENHA = "admin123"
    senha = input("Digite a senha: ")
    if senha != SENHA:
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
        opcao = input("Escolha: ")
        if opcao == "1":
            livraria.listar_catalogo()
        elif opcao == "2":
            prever_vendas(livraria._catalogo)
        elif opcao == "3":
            titulo = input("Digite o título do livro: ")
            autor = input("Digite o autor do livro: ")
            genero = input("Digite o gênero do livro: ")
            preco = float(input("Digite o preço do livro: "))
            livro = Livro(titulo, preco, autor, genero)
            livraria.adicionar_no_catalogo(livro)
            adicionar_livro(titulo, autor, preco, genero) 
            print("Livro adicionado ao catálogo!")

        elif opcao == '4':
            break
        elif opcao == "5":
            print("Até logo!")
            exit()
        else:
            print("Opção inválida! Digite 1, 2, 3, 4 ou 5.")

def LivrariaApp():
    livraria = Livraria("Curadoria Brasileira", "Literatura Brasileira")
    carrinho = []
    carregar_catalogo(livraria)

    while True:
        print("\nBem-vinda à Curadoria Brasileira!")
        print("=" * 30)
        print("1. Área do Cliente")
        print("2. Área do Administrador")
        print("3. Sair")
        opcao = input("Escolha: ")
        if opcao == "1":
            menu_cliente(livraria, carrinho)
        elif opcao == "2":
            menu_administrador(livraria)
        elif opcao == "3":
            print("Até logo!")
            break
        else:
            print("Opção inválida! Digite 1, 2 ou 3.")

if __name__ == '__main__':
    LivrariaApp()