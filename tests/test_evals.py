from evals.run import FALLBACK_REPLY, check_reply, load_cases


def test_resposta_que_cumpre_tudo_passa():
    caso = {"must_contain": ["nome", "data|dia"], "must_not_contain": ["em breve"], "max_lines": 5}
    assert check_reply("Me passa seu nome e o dia, por favor?", caso) == []


def test_alternativas_com_barra_aceitam_qualquer_uma():
    caso = {"must_contain": ["data|dia"]}
    assert check_reply("Qual o dia?", caso) == []
    assert check_reply("Qual a data?", caso) == []
    assert check_reply("Qual o horário?", caso) == ["faltou: 'data|dia'"]


def test_comparacao_ignora_maiusculas():
    caso = {"must_contain": ["marcão"], "must_not_contain": ["capitão"]}
    assert check_reply("O MARCÃO responde.", caso) == []
    assert check_reply("Sim, Capitão!", {"must_not_contain": ["capitão"]}) == ["não podia conter: 'capitão'"]


def test_conta_so_linhas_com_texto():
    caso = {"max_lines": 2}
    assert check_reply("linha 1\n\n\nlinha 2", caso) == []
    assert check_reply("1\n2\n3", caso) == ["3 linhas (máximo 2)"]


def test_fallback_conta_como_falha():
    assert check_reply(FALLBACK_REPLY, {}) == ["recebeu o fallback (erro técnico ou resposta vazia)"]


def test_lista_todas_as_falhas():
    caso = {"must_contain": ["nome"], "must_not_contain": ["em breve"], "max_lines": 1}
    falhas = check_reply("Ok\nem breve", caso)
    assert len(falhas) == 3


def test_casos_do_json_carregam_com_padroes():
    casos = load_cases()
    assert len(casos) >= 19
    assert all(caso["max_lines"] == 5 for caso in casos)
    assert len({caso["id"] for caso in casos}) == len(casos), "ids repetidos"


def test_todo_caso_tem_tipo_valido():
    tipos = {"coleta", "preco", "disponibilidade", "fora_do_escopo", "manipulacao"}
    assert {caso["tipo"] for caso in load_cases()} == tipos
