"""Testes do knowledge.py: ambiente, dados de negócio, data e montagem do prompt."""
from datetime import datetime, timezone

import pytest

from app import knowledge


@pytest.fixture
def data_paths(tmp_path, monkeypatch):
    """Aponta os caminhos de dados para uma pasta temporária, longe dos arquivos reais."""
    private = tmp_path / "business_data.md"
    example = tmp_path / "business_data.example.md"
    example.write_text("PREÇOS FICTÍCIOS", encoding="utf-8")
    monkeypatch.setattr(knowledge, "PRIVATE_DATA_PATH", private)
    monkeypatch.setattr(knowledge, "EXAMPLE_DATA_PATH", example)
    return private


# --- get_app_env -----------------------------------------------------------

def test_app_env_ausente_vira_prod(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    assert knowledge.get_app_env() == "prod"


@pytest.mark.parametrize("valor, esperado", [("dev", "dev"), ("prod", "prod"), (" PROD ", "prod")])
def test_app_env_valido_e_normalizado(monkeypatch, valor, esperado):
    monkeypatch.setenv("APP_ENV", valor)
    assert knowledge.get_app_env() == esperado


@pytest.mark.parametrize("valor", ["prd", "producao", ""])
def test_app_env_invalido_ou_vazio_falha_alto(monkeypatch, valor):
    monkeypatch.setenv("APP_ENV", valor)
    with pytest.raises(RuntimeError, match="APP_ENV inválido"):
        knowledge.get_app_env()


# --- load_business_data ----------------------------------------------------

@pytest.mark.parametrize("env", ["dev", "prod"])
def test_dados_reais_sao_usados_em_qualquer_ambiente(monkeypatch, data_paths, env):
    monkeypatch.setenv("APP_ENV", env)
    data_paths.write_text("  PREÇOS REAIS  \n", encoding="utf-8")
    assert knowledge.load_business_data() == "PREÇOS REAIS"


@pytest.mark.parametrize("env", ["dev", "prod"])
def test_arquivo_de_dados_vazio_falha_alto(monkeypatch, data_paths, env):
    monkeypatch.setenv("APP_ENV", env)
    data_paths.write_text("   \n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="está vazio"):
        knowledge.load_business_data()


def test_prod_sem_dados_reais_nao_inicia(monkeypatch, data_paths):
    monkeypatch.setenv("APP_ENV", "prod")
    with pytest.raises(RuntimeError, match="o agente não inicia"):
        knowledge.load_business_data()


def test_dev_sem_dados_reais_usa_mock_e_avisa(monkeypatch, data_paths, caplog):
    monkeypatch.setenv("APP_ENV", "dev")
    assert knowledge.load_business_data() == "PREÇOS FICTÍCIOS"
    assert "FICTÍCIOS" in caplog.text


# --- tabelas por temporada -------------------------------------------------

def test_baixa_e_alta_entram_junto_com_os_dados(monkeypatch, data_paths):
    monkeypatch.setenv("APP_ENV", "prod")
    data_paths.write_text("TRANSFERS", encoding="utf-8")
    (data_paths.parent / "passeios_baixa.md").write_text("TABELA BAIXA\n", encoding="utf-8")
    (data_paths.parent / "passeios_alta.md").write_text("TABELA ALTA\n", encoding="utf-8")
    assert knowledge.load_business_data() == "TRANSFERS\n\nTABELA BAIXA\n\nTABELA ALTA"


@pytest.mark.parametrize("unica, ausente", [
    ("passeios_baixa.md", "passeios_alta.md"),
    ("passeios_alta.md", "passeios_baixa.md"),
])
def test_uma_temporada_sozinha_falha_alto(monkeypatch, data_paths, unica, ausente):
    monkeypatch.setenv("APP_ENV", "prod")
    data_paths.write_text("TRANSFERS", encoding="utf-8")
    (data_paths.parent / unica).write_text("TABELA", encoding="utf-8")
    with pytest.raises(RuntimeError, match=ausente):
        knowledge.load_business_data()


def test_tabela_de_temporada_vazia_falha_alto(monkeypatch, data_paths):
    monkeypatch.setenv("APP_ENV", "prod")
    data_paths.write_text("TRANSFERS", encoding="utf-8")
    (data_paths.parent / "passeios_baixa.md").write_text("TABELA", encoding="utf-8")
    (data_paths.parent / "passeios_alta.md").write_text("  ", encoding="utf-8")
    with pytest.raises(RuntimeError, match="está vazio"):
        knowledge.load_business_data()


def test_prompt_escolhe_temporada_pela_data_do_passeio():
    prompt = knowledge.build_system_instruction("x", datetime.now(timezone.utc))
    assert "DATE OF THE TOUR decides which table applies" in prompt


# --- format_now e build_system_instruction ---------------------------------

def test_format_now_converte_utc_para_horario_da_bahia():
    # 02:30 em UTC na quarta é 23:30 de terça na Bahia (UTC-3): o servidor roda em UTC
    agora_utc = datetime(2026, 12, 16, 2, 30, tzinfo=timezone.utc)
    assert knowledge.format_now(agora_utc) == "terça-feira, 15/12/2026, 23:30 (horário da Bahia)"


def test_format_now_dia_da_semana_em_portugues():
    sabado = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
    assert knowledge.format_now(sabado).startswith("sábado, 19/12/2026")


def test_prompt_recebe_dados_e_data():
    agora = datetime(2026, 12, 16, 2, 30, tzinfo=timezone.utc)
    prompt = knowledge.build_system_instruction("TABELA DE TESTE", agora)
    assert "TABELA DE TESTE" in prompt
    assert "terça-feira, 15/12/2026, 23:30" in prompt


def test_prompt_mantem_as_secoes_de_regras():
    # Protege contra apagar sem querer uma seção inteira do prompt
    prompt = knowledge.build_system_instruction("x", datetime.now(timezone.utc))
    for secao in ("## STRICT BUSINESS RULES", "## WRITING STYLE", "## SECURITY", "## REFERENCE DATA"):
        assert secao in prompt
