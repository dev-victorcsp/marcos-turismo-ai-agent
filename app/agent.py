# app/agent.py
import functools
import logging
import random
import time
from datetime import datetime

import httpx2
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError

from app.knowledge import BAHIA_TZ, build_system_instruction, load_business_data

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "gemini-3.5-flash-lite"
# Sem timeout, uma chamada travada fica pendurada para sempre. 20 s por tentativa:
# no pior caso (3 tentativas + esperas) o cliente recebe o fallback em ~1 minuto.
REQUEST_TIMEOUT_MS = 20_000
# Teto de tamanho da resposta: limita custo e respostas longas demais para WhatsApp.
MAX_OUTPUT_TOKENS = 1024
MAX_RETRIES = 3
BASE_DELAY_SECONDS = 1.0
# Só erros transitórios valem nova tentativa: timeout (408), cota (429),
# falhas do servidor (5xx) e sobrecarga (529). Chave inválida (401/403) não melhora repetindo.
RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504, 529}


@functools.cache
def get_gemini_client() -> genai.Client:
    """
    Cria o cliente do Gemini na primeira chamada, não no import, e reaproveita depois.
    Assim importar este módulo não exige GEMINI_API_KEY (bom para testes),
    e a chave é lida só depois de o .env ter sido carregado.
    """
    return genai.Client(http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS))


# Usado quando o Gemini falha. Diz a verdade e não promete prazo nem aviso que não existe:
# com a coexistência, o Marcão vê esta mesma conversa no app dele.
FALLBACK_REPLY = (
    "Desculpe, tive um problema técnico agora. "
    "Pode mandar sua mensagem de novo em alguns minutos? "
    "Se preferir, o Marcão responde por aqui assim que puder."
)


def _backoff_delay(attempt: int) -> float:
    """Espera exponencial (1 s, 2 s, 4 s...) mais ruído aleatório (jitter)."""
    return BASE_DELAY_SECONDS * (2 ** (attempt - 1)) + random.uniform(0.1, 0.5)


def _extract_text(response: types.GenerateContentResponse) -> str:
    """Devolve o texto da resposta, registrando no log quando ela vem vazia ou cortada."""
    text = (response.text or "").strip()
    finish_reason = response.candidates[0].finish_reason if response.candidates else None

    if not text:
        # Resposta bloqueada por filtro de segurança ou vazia: antes virava fallback sem registro
        logger.warning(
            "Resposta vazia do Gemini (finish_reason=%s, prompt_feedback=%s)",
            finish_reason, response.prompt_feedback,
        )
        return FALLBACK_REPLY

    if finish_reason == types.FinishReason.MAX_TOKENS:
        logger.warning("Resposta cortada no limite de %d tokens.", MAX_OUTPUT_TOKENS)

    return text


def generate_customer_reply(user_message: str, business_data: str) -> str:
    """
    Gera uma resposta de atendimento com base nas regras da Marcos Turismo.
    Repete só falhas transitórias (API e rede), com exponential backoff e jitter.
    Erros de programação (TypeError, KeyError...) não são capturados: sobem com o
    traceback completo, porque repetir um bug não o conserta.
    """
    # Montado a cada mensagem para a data e a hora estarem sempre atuais
    config = types.GenerateContentConfig(
        system_instruction=build_system_instruction(business_data, datetime.now(BAHIA_TZ)),
        # Temperatura baixa reduz criatividade e mantém aderência estrita à tabela
        temperature=0.3,
        max_output_tokens=MAX_OUTPUT_TOKENS,
    )

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = get_gemini_client().models.generate_content(
                model=DEFAULT_MODEL, contents=user_message, config=config
            )
        except APIError as error:
            if error.code not in RETRYABLE_STATUS_CODES:
                logger.error("Gemini recusou a chamada (status=%s): %s", error.code, error.message)
                return FALLBACK_REPLY
            logger.warning(
                "Gemini status=%s na tentativa %d/%d: %s",
                error.code, attempt, MAX_RETRIES, error.message,
            )
        except httpx2.TransportError as error:
            # Timeout, conexão recusada, DNS... (o SDK usa httpx2 por baixo)
            logger.warning(
                "Falha de rede (%s) na tentativa %d/%d", type(error).__name__, attempt, MAX_RETRIES
            )
        else:
            return _extract_text(response)

        if attempt < MAX_RETRIES:
            delay = _backoff_delay(attempt)
            logger.info("Nova tentativa em %.2fs", delay)
            time.sleep(delay)

    logger.error("Gemini indisponível após %d tentativas; usando o fallback.", MAX_RETRIES)
    return FALLBACK_REPLY


if __name__ == "__main__":
    # Ponto de entrada: o único lugar que carrega o .env (não sobrescreve variáveis já definidas)
    load_dotenv()

    # Bibliotecas só mostram avisos; o nosso código ("app") mostra também INFO
    logging.basicConfig(
        level=logging.WARNING,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    logging.getLogger("app").setLevel(logging.INFO)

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
