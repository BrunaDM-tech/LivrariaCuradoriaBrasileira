import numpy as np
from sklearn.linear_model import LinearRegression
import random

def gerar_historico(seed):
    random.seed(seed)
    base = random.randint(20, 50)
    return [base + (i * random.randint(3, 10)) for i in range(6)]

def prever_vendas(catalogo):
    print('\n Previsão de vendas — Próximo mês')
    print('=' * 55)

    meses = np.array([1, 2, 3, 4, 5, 6]).reshape(-1, 1)
    proximo_mes = np.array([[7]])

    for livro in catalogo:
        seed = sum(ord(c) for c in livro._titulo)
        historico = gerar_historico(seed)
        y = np.array(historico)
        modelo = LinearRegression()
        modelo.fit(meses, y)
        previsao = max(0, int(modelo.predict(proximo_mes)[0]))
        barras_cheias = min(previsao // 10, 10)        
        barras = '█' * barras_cheias + '░' * (10 - barras_cheias)  
        print(f'  {livro._titulo[:25]:<25} {barras} {previsao} un.')  

    print('=' * 55)  