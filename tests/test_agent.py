"""Testes do agent.py com o Gemini simulado: nenhuma chamada real, nenhuma chave necessária."""
import logging
from types import SimpleNamespace

import httpx2
import pytest
from google.genai import types
from google.genai.errors import APIError

from app import agent


def resposta(texto="Olá!", finish_reason=types.FinishReason.STOP, prompt_feedback=None):
    """Imita só os campos da resposta do Gemini que o agent.py usa."""
    return SimpleNamespace(
        text=texto,
        prompt_feedback=prompt_feedback,
        candidates=[SimpleNamespace(finish_reason=finish_reason)],
    )


def erro_api(code):
    return APIError(code, {"error": {"code": code, "message": f"erro {code}", "status": "X"}})


class GeminiFalso:
    """Devolve (ou lança) os itens da fila, um por chamada, e guarda os argumentos recebidos."""

    def __init__(self, *itens):
        self.fila = list(itens)
        self.chamadas = []
        self.models = self  # o código chama client.models.generate_content(...)

    def generate_content(self, **kwargs):
        self.chamadas.append(kwargs)
        item = self.fila.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture
def esperas(monkeypatch):
    """Troca o time.sleep por uma lista: o teste não espera de verdade e vê os atrasos."""
    registradas = []
    monkeypatch.setattr(agent.time, "sleep", registradas.append)
    return registradas


@pytest.fixture
def usar_gemini(monkeypatch):
    def _usar(*itens):
        falso = GeminiFalso(*itens)
        monkeypatch.setattr(agent, "get_gemini_client", lambda: falso)
        return falso
    return _usar


def responder(mensagem="oi"):
    return agent.generate_customer_reply(mensagem, "TABELA DE TESTE")


# --- caminho feliz ---------------------------------------------------------

def test_sucesso_na_primeira_tentativa(usar_gemini, esperas):
    gemini = usar_gemini(resposta("Olá, tudo bem?"))
    assert responder() == "Olá, tudo bem?"
    assert len(gemini.chamadas) == 1
    assert esperas == []


def test_configuracao_enviada_ao_gemini(usar_gemini, esperas):
    gemini = usar_gemini(resposta())
    responder("quanto custa?")
    chamada = gemini.chamadas[0]
    config = chamada["config"]
    assert chamada["contents"] == "quanto custa?"
    assert chamada["model"] == agent.DEFAULT_MODEL
    assert config.temperature == 0.3
    assert config.max_output_tokens == agent.MAX_OUTPUT_TOKENS
    assert "TABELA DE TESTE" in config.system_instruction
    assert "(horário da Bahia)" in config.system_instruction


# --- retry -----------------------------------------------------------------

@pytest.mark.parametrize("code", [408, 429, 500, 503, 529])
def test_erro_transitorio_repete_e_depois_responde(usar_gemini, esperas, code):
    gemini = usar_gemini(erro_api(code), resposta("Voltei!"))
    assert responder() == "Voltei!"
    assert len(gemini.chamadas) == 2
    assert len(esperas) == 1


def test_erro_transitorio_persistente_usa_fallback(usar_gemini, esperas, caplog):
    gemini = usar_gemini(erro_api(503), erro_api(503), erro_api(503))
    assert responder() == agent.FALLBACK_REPLY
    assert len(gemini.chamadas) == agent.MAX_RETRIES
    assert len(esperas) == agent.MAX_RETRIES - 1  # não espera depois da última tentativa
    assert "indisponível após 3 tentativas" in caplog.text


@pytest.mark.parametrize("code", [400, 401, 403, 404])
def test_erro_permanente_nao_repete(usar_gemini, esperas, caplog, code):
    gemini = usar_gemini(erro_api(code))
    assert responder() == agent.FALLBACK_REPLY
    assert len(gemini.chamadas) == 1
    assert esperas == []
    assert any(r.levelno == logging.ERROR for r in caplog.records)


@pytest.mark.parametrize("falha", [httpx2.ReadTimeout("timeout"), httpx2.ConnectError("recusada")])
def test_falha_de_rede_repete(usar_gemini, esperas, falha):
    gemini = usar_gemini(falha, resposta("Voltei!"))
    assert responder() == "Voltei!"
    assert len(gemini.chamadas) == 2


def test_espera_cresce_a_cada_tentativa(usar_gemini, esperas, monkeypatch):
    monkeypatch.setattr(agent.random, "uniform", lambda a, b: 0.0)  # tira o jitter
    usar_gemini(erro_api(503), erro_api(503), erro_api(503))
    responder()
    assert esperas == [1.0, 2.0]


def test_bug_de_programacao_nao_e_repetido(usar_gemini, esperas):
    gemini = usar_gemini(TypeError("argumento errado"))
    with pytest.raises(TypeError):
        responder()
    assert len(gemini.chamadas) == 1


# --- conteúdo da resposta ---------------------------------------------------

@pytest.mark.parametrize("texto", [None, "", "   "])
def test_resposta_vazia_usa_fallback_e_registra(usar_gemini, esperas, caplog, texto):
    usar_gemini(resposta(texto, finish_reason=types.FinishReason.SAFETY, prompt_feedback="BLOCKED"))
    assert responder() == agent.FALLBACK_REPLY
    assert "Resposta vazia" in caplog.text


def test_resposta_cortada_e_entregue_mas_registrada(usar_gemini, esperas, caplog):
    usar_gemini(resposta("Texto cortad", finish_reason=types.FinishReason.MAX_TOKENS))
    assert responder() == "Texto cortad"
    assert "cortada" in caplog.text


def test_fallback_nao_promete_prazo():
    # A regra do prompt também vale para o texto fixo
    for proibido in ("em breve", "em instantes", "agenda"):
        assert proibido not in agent.FALLBACK_REPLY
