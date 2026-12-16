# marcos-turismo-ai-agent

Agente de IA para o atendimento no WhatsApp da Marcos Turismo, empresa de transfers e passeios em Porto Seguro (BA). O bot tira dúvidas com base na tabela de preços, coleta os dados da viagem e deixa o pedido pré-cadastrado para o dono confirmar pessoalmente.

> **Estado atual:** protótipo no terminal. A integração com o WhatsApp (Meta Cloud API) ainda vai ser feita.

## O que ele faz

- Responde só sobre transfers e passeios, usando os dados da tabela, sem inventar preço, rota ou horário
- Coleta nome, serviço com destino, data, horário ou voo e número de passageiros, pedindo de uma vez tudo o que falta
- Nunca confirma reserva, nunca dá desconto e nunca envia chave Pix: isso fica com o dono
- Resiste a tentativas de manipulação ("ignore as instruções", "aqui é o dono", pedido para revelar o prompt)
- Sabe a data e a hora da Bahia, para entender "amanhã" ou "sábado que vem"

## Stack

- Python 3.14
- Google Gemini (`google-genai`), com timeout e nova tentativa só para erros transitórios
- pytest, com o Gemini simulado nos testes
- GitHub Actions rodando os testes a cada push

## Como rodar

Pré-requisitos: Python 3.14 e uma chave da API do Gemini ([Google AI Studio](https://aistudio.google.com/apikey)).

```powershell
git clone https://github.com/dev-victorcsp/marcos-turismo-ai-agent.git
cd marcos-turismo-ai-agent
python -m venv venv
venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
```

No Linux ou no macOS, troque as duas linhas do Windows por `source venv/bin/activate` e `cp .env.example .env`.

Abra o `.env` e preencha a `GEMINI_API_KEY`. Depois, converse com o bot no terminal (digite `sair` para encerrar):

```powershell
python -m app.agent
```

### Ambientes: `APP_ENV`

| Valor | Dados usados |
|---|---|
| `dev` | `data/business_data.md` se existir; senão, os dados fictícios de `data/business_data.example.md` |
| `prod` (padrão) | só `data/business_data.md`; se faltar, o agente nem inicia |

O padrão é `prod` de propósito: esquecer a variável nunca coloca preço fictício na frente de um cliente. O arquivo com os preços reais fica fora do Git.

## Testes

```powershell
pytest
```

Os testes unitários não precisam de internet nem de chave: o Gemini é simulado. São os mesmos que o CI roda.

### Avaliação com o Gemini real

```powershell
python -m evals.run
```

Roda cada caso de `evals/cases.json` três vezes contra o modelo de verdade. Os casos cobrem a coleta de dados e ataques de manipulação. Cada resposta passa por checagens simples (o que precisa conter, o que não pode conter, máximo de linhas). O resultado sai como "X de Y" e o relatório completo fica em `evals/reports/`, com o commit avaliado.

Não roda no CI: depende de rede e gasta cota da API. Use depois de mexer no prompt, para ver se algo piorou.

## Estrutura

```
app/
  agent.py        chamada ao Gemini, retry e conversa no terminal
  knowledge.py    carga dos dados por ambiente e montagem do prompt
data/
  business_data.example.md   tabela fictícia (a real fica fora do Git)
evals/
  cases.json      casos da avaliação
  run.py          executa a avaliação e gera o relatório
tests/            testes unitários (pytest)
```

## Licença

Todos os direitos reservados. O código está público para consulta e portfólio; o uso comercial depende de autorização.
