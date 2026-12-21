import random

import numpy as np
from sklearn.linear_model import LinearRegression

MONTHS = np.array([1, 2, 3, 4, 5, 6]).reshape(-1, 1)
NEXT_MONTH = np.array([[7]])


def generate_history(seed):
    random.seed(seed)
    base = random.randint(20, 50)
    return [base + (i * random.randint(3, 10)) for i in range(6)]


def forecast_title(title):
    """Simulated sales of the last 6 months and the forecast for the next month."""
    seed = sum(ord(c) for c in title)
    history = generate_history(seed)
    model = LinearRegression()
    model.fit(MONTHS, np.array(history))
    prediction = max(0, int(model.predict(NEXT_MONTH)[0]))
    return history, prediction


def predict_sales(catalog):
    print('\n Previsão de vendas — Próximo mês')
    print('=' * 55)

    for book in catalog:
        _, prediction = forecast_title(book._title)
        filled_bars = min(prediction // 10, 10)
        bars = '█' * filled_bars + '░' * (10 - filled_bars)
        print(f'  {book._title[:25]:<25} {bars} {prediction} un.')

    print('=' * 55)
