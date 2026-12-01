import os

import anthropic
from dotenv import load_dotenv

load_dotenv()

def generate_synopsis(title, author):
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    print(f"\n Gerando sinopse de '{title}'...")

    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=300,
            messages=[{
                "role": "user",
                "content": f"Escreva uma sinopse curta e envolvente do livro '{title}' de {author}. Máximo 3 parágrafos."}])
        return response.content[0].text
    except anthropic.APIError:
        return "Sinopse indisponível no momento."