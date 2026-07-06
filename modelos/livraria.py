from database import listar_livros_por_genero, listar_livros_por_preco_maximo
from modelos.catalogo.livro import Livro


class Livraria:
    def __init__(self, nome, categoria):
        self.nome = nome
        self._categoria = categoria
        self._catalogo = []

    def adicionar_no_catalogo(self, livro):
        self._catalogo.append(livro)

    def listar_catalogo(self):
        print(f'\n Catálogo - {self.nome}')
        print('=' * 50)
        for i, livro in enumerate(self._catalogo, start=1):
            print(f'  {i}. Título:  {livro._titulo}')
            print(f'     Autor:   {livro.autor}')
            print(f'     Gênero:  {livro.genero}')
            print(f'     Preço:   R${livro._preco:.2f}')
            print('-' * 50)

    def listar_livros_por_genero(self, genero):
        print(f'\nLivros do gênero {genero}:')
        print('=' * 50)
        linhas = listar_livros_por_genero(genero)
        encontrados = []
        if not linhas:
            print(f'Nenhum livro encontrado no gênero "{genero}".')
            return encontrados
        for id, titulo, autor, preco, genero_db in linhas:
            livro = Livro(titulo, preco, autor, genero_db)
            print(f'  Título: {livro._titulo}')
            print(f'  Autor:  {livro.autor}')
            print(f'  Preço:  R${livro._preco:.2f}')
            print('-' * 50)
            encontrados.append(livro)
        return encontrados

    def filtrar_por_preco(self, preco_maximo):
        print(f'\nLivros até R${preco_maximo:.2f}:')
        print('=' * 50)
        linhas = listar_livros_por_preco_maximo(preco_maximo)
        encontrados = []
        if not linhas:
            print(f'Nenhum livro encontrado até R${preco_maximo:.2f}.')
            return encontrados
        for id, titulo, autor, preco, genero in linhas:
            livro = Livro(titulo, preco, autor, genero)
            print(f'  Título: {livro._titulo}')
            print(f'  Autor:  {livro.autor}')
            print(f'  Preço:  R${livro._preco:.2f}')
            print('-' * 50)
            encontrados.append(livro)
        return encontrados