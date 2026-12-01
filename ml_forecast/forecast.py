import random

import numpy as np
from sklearn.linear_model import LinearRegression


def generate_history(seed):
    random.seed(seed)
    base = random.randint(20, 50)
    return [base + (i * random.randint(3, 10)) for i in range(6)]


def predict_sales(catalog):
    print('\n Previsão de vendas — Próximo mês')
    print('=' * 55)

    months = np.array([1, 2, 3, 4, 5, 6]).reshape(-1, 1)
    next_month = np.array([[7]])

    for book in catalog:
        seed = sum(ord(c) for c in book._title)
        history = generate_history(seed)
        y = np.array(history)
        model = LinearRegression()
        model.fit(months, y)
        prediction = max(0, int(model.predict(next_month)[0]))
        filled_bars = min(prediction // 10, 10)
        bars = '█' * filled_bars + '░' * (10 - filled_bars)
        print(f'  {book._title[:25]:<25} {bars} {prediction} un.')

    print('=' * 55)