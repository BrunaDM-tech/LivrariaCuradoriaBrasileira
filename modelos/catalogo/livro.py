from modelos.catalogo.item_catalogo import ItemCatalogo

class Livro(ItemCatalogo):
    def __init__(self, titulo, preco, autor, genero):
        super().__init__(titulo, preco)
        self.autor = autor
        self.genero = genero

    def __str__(self):
        return self._titulo

    def aplicar_desconto(self):
        self._preco -= self._preco * 0.10