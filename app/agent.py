# app/agent.py
import random
import time
from datetime import datetime
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError
from app.knowledge import BAHIA_TZ, build_system_instruction, load_business_data

# Carrega as variáveis de ambiente definidas no arquivo .env
load_dotenv()

# Inicializa o cliente oficial do Gemini utilizando GEMINI_API_KEY do ambiente
gemini_client = genai.Client()

DEFAULT_MODEL = "gemini-3.5-flash-lite"
MAX_RETRIES = 3
BASE_DELAY_SECONDS = 1.0
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}

# Usado quando o Gemini falha. Diz a verdade e não promete prazo nem aviso que não existe:
# com a coexistência, o Marcão vê esta mesma conversa no app dele.
FALLBACK_REPLY = (
    "Desculpe, tive um problema técnico agora. "
    "Pode mandar sua mensagem de novo em alguns minutos? "
    "Se preferir, o Marcão responde por aqui assim que puder."
)


def generate_customer_reply(user_message: str, business_data: str) -> str:
    """
    Gera uma resposta de atendimento com base nas regras da Marcos Turismo.
    Aplica retentativas com exponential backoff e jitter para falhas transitórias.
    """
    # Montado a cada mensagem para a data e a hora estarem sempre atuais
    system_instruction = build_system_instruction(business_data, datetime.now(BAHIA_TZ))

    for attempt in range(MAX_RETRIES):
        try:
            response = gemini_client.models.generate_content(
                model=DEFAULT_MODEL,
                contents=user_message,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    # Temperatura baixa reduz criatividade e mantém aderência estrita à tabela
                    temperature=0.3,
                ),
            )
            return response.text or FALLBACK_REPLY

        except APIError as error:
            is_retryable = error.code in RETRYABLE_STATUS_CODES
            print(
                f"[agent] Gemini APIError (status={error.code}) "
                f"na tentativa {attempt + 1}/{MAX_RETRIES}: {error.message}"
            )

            # Aborta imediatamente se for erro permanente (ex: chave inválida) ou última tentativa
            if not is_retryable or attempt == MAX_RETRIES - 1:
                break

            # Calcula espera exponencial (1s, 2s...) + ruído aleatório (jitter)
            backoff_delay = (BASE_DELAY_SECONDS * (2 ** attempt)) + random.uniform(0.1, 0.5)
            print(f"[agent] Aguardando {backoff_delay:.2f}s antes da próxima tentativa...")
            time.sleep(backoff_delay)

        except Exception as error:
            # Captura falhas inesperadas de rede/conexão local
            print(f"[agent] Erro inesperado na tentativa {attempt + 1}/{MAX_RETRIES}: {error}")
            if attempt == MAX_RETRIES - 1:
                break
            time.sleep(BASE_DELAY_SECONDS)

    return FALLBACK_REPLY


if __name__ == "__main__":
    # Carregado uma vez, na inicialização: se faltar configuração, falha aqui, antes de atender
    business_data = load_business_data()

    print("=== Teste do Agente Marcos Turismo (digite 'sair' para encerrar) ===")
    while True:
        user_input = input("\nTurista: ").strip()
        if user_input.lower() == "sair":
            break
        if not user_input:
            continue

        assistant_reply = generate_customer_reply(user_input, business_data)
        print(f"\nBot Marcão: {assistant_reply}")