import anthropic
import os
from dotenv import load_dotenv

load_dotenv()

def gerar_sinopse(titulo, autor):
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    print(f"\n Gerando sinopse de '{titulo}'...")

    resposta = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=300,
        messages=[{
            "role": "user",
            "content": f"Escreva uma sinopse curta e envolvente do livro '{titulo}' de {autor}. Máximo 3 parágrafos."}])

    return resposta.content[0].text