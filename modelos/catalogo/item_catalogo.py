from abc import ABC, abstractmethod

class ItemCatalogo(ABC):
    def __init__(self, titulo, preco):
        self._titulo = titulo
        self._preco = preco

    @abstractmethod
    def aplicar_desconto(self):
        pass