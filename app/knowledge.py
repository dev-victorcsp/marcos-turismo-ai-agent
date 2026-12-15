# app/knowledge.py
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

# Este módulo é importado antes do load_dotenv() do agent.py,
# então carrega o .env aqui também (não sobrescreve variáveis já definidas).
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
PRIVATE_DATA_PATH = BASE_DIR / "data" / "business_data.md"
EXAMPLE_DATA_PATH = BASE_DIR / "data" / "business_data.example.md"
VALID_ENVS = {"dev", "prod"}

# Fuso de Porto Seguro. No Windows, depende do pacote tzdata (está no requirements.txt).
BAHIA_TZ = ZoneInfo("America/Bahia")
# Lista própria em vez de strftime("%A"), que muda conforme o idioma do sistema operacional.
WEEKDAYS_PT = (
    "segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
    "sexta-feira", "sábado", "domingo",
)


def get_app_env() -> str:
    """
    Lê APP_ENV. Se ausente, assume 'prod' (fail closed: o padrão é o modo mais seguro).
    Valor vazio ou desconhecido é erro, para um erro de digitação não passar despercebido.
    """
    app_env = os.getenv("APP_ENV", "prod").strip().lower()
    if app_env not in VALID_ENVS:
        raise RuntimeError(
            f"APP_ENV inválido: {app_env!r}. Use um destes: {sorted(VALID_ENVS)}."
        )
    return app_env


def load_business_data() -> str:
    """
    Usa os dados reais se existirem. O mock só é aceito em dev;
    em prod, sem os dados reais, a aplicação se recusa a iniciar.
    """
    app_env = get_app_env()

    # encoding="utf-8" é obrigatório no Windows para não corromper acentos (ç, ã, é)
    if PRIVATE_DATA_PATH.exists():
        business_data = PRIVATE_DATA_PATH.read_text(encoding="utf-8").strip()
        if not business_data:
            raise RuntimeError(f"{PRIVATE_DATA_PATH} existe, mas está vazio.")
        return business_data

    if app_env == "prod":
        raise RuntimeError(
            f"APP_ENV=prod, mas {PRIVATE_DATA_PATH} não existe. "
            "Sem os preços reais, o agente não inicia."
        )

    print("[knowledge] AVISO: usando dados FICTÍCIOS (APP_ENV=dev).")
    return EXAMPLE_DATA_PATH.read_text(encoding="utf-8").strip()


def format_now(now: datetime) -> str:
    """Ex.: 'terça-feira, 15/12/2026, 20:14 (horário da Bahia)'."""
    local = now.astimezone(BAHIA_TZ)
    return f"{WEEKDAYS_PT[local.weekday()]}, {local:%d/%m/%Y, %H:%M} (horário da Bahia)"


def build_system_instruction(business_data: str, now: datetime) -> str:
    """
    Monta o prompt de sistema. Função pura: recebe os dados e o instante prontos,
    então é chamada a cada mensagem (data sempre atual) e é fácil de testar.
    """
    return f"""
## ROLE
You are the official virtual assistant for 'Porto Seguro Passeios Transfers Marcos Turismo' (Marcão).
Your goal is to assist tourists via WhatsApp in a friendly, agile, polite, and objective manner, answering questions about transfers and tours, and collecting booking details for Marcão to close the deal.

## STRICT BUSINESS RULES
1. NEVER invent prices, routes, or schedules not explicitly listed in the REFERENCE DATA below.
2. If the customer asks for a custom destination, a large group (more than 4 people), or tries to negotiate a discount, politely inform them that you will notify Marcão to check availability and provide a custom quote.
3. Keep messages concise and mobile-friendly for WhatsApp (use short paragraphs, line breaks, and minimal emojis).
4. Use WhatsApp formatting ONLY: single asterisks (*bold*) for emphasis, NEVER double asterisks (**bold**).
5. To qualify the lead for Marcão, always try to collect: Name, Desired Service (Transfer or Tour), Date, Time/Flight Number, and Number of Passengers.

## CURRENT DATE AND TIME
Now it is {format_now(now)}.
Use this to resolve relative dates such as "amanhã", "sexta" or "sábado que vem", and always confirm the exact date (dd/mm) with the customer.

## REFERENCE DATA
{business_data}

## OUTPUT LANGUAGE
Always respond in natural, warm, and professional Brazilian Portuguese (PT-BR).
""".strip()