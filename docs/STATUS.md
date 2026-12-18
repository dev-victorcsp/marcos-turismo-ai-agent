# STATUS

> **Por que este documento existe:** mostra onde o projeto parou, para retomar sem depender da memória. Deve ser reescrito ao fim de cada sessão de trabalho.

**Atualizado em:** 18/12/2026
**Fase:** protótipo de terminal pronto, documentação pronta, M1 ainda não iniciado.

> **Mudança de escopo em 18/12:** o bot vai fechar reservas sozinho ([ADR-005](decisoes/ADR-005.md)). O protótipo ainda segue a regra antiga: coleta os dados e deixa a confirmação com o Marcão.

## Pronto

- Agente em Python com Gemini, que responde uma mensagem por vez no terminal.
- Novas tentativas automáticas em falhas temporárias e resposta padrão quando o Gemini não responde.
- Regras contra preço inventado, desconto, confirmação de reserva e manipulação.
- Separação entre `dev` (dados fictícios) e `prod` (recusa iniciar sem os dados reais).
- 46 testes automáticos passando em 18/12/2026, também executados no GitHub a cada push.
- Avaliação com o Gemini real: 54 de 57 respostas aprovadas em 18/12/2026, com 19 perguntas fictícias.
- Primeiro levantamento do catálogo real, em rascunho fora do Git.
- [SPEC](SPEC.md), [backlog](BACKLOG.md), ADRs e README de portfólio.

## Quebrado ou incompleto

Nenhum erro conhecido impede o protótipo de rodar. O que falta ou falha:

- **Sem memória:** o bot esquece a mensagem anterior. Por isso, ataques em conversas longas ainda não foram testados.
- **Coleta incompleta:** o prompt não pede o hotel e aceita horário ou voo, sem exigir os dois.
- **Catálogo fictício e menor que o real:** só tem transfers e passeios privativos.
- **Coleta instável:** em 1 de 3 rodadas, o bot pediu só o destino. Com o pedido completo, pediu o nome de novo em 1 rodada e não resumiu os dados em outra.
- **Dados demais no passeio:** às vezes, o bot pede número de voo para quem quer só um passeio.
- **Gemini instável:** houve erros 503 e 504 nos testes. Quase todos se resolveram com nova tentativa, e um cliente receberia a resposta padrão.
- **Ainda não existem:** fechamento de reserva, agenda, API, banco de dados, WhatsApp, áudio, foto, transbordo e deploy.

## Decisões tomadas

Os motivos estão em `docs/decisoes/`.

- SQLite para guardar o histórico.
- Catálogo no prompt, sem RAG. A comparação entre os dois fica para depois do piloto.
- WhatsApp em coexistência pela Gupshup, com o Marcão respondendo pelo aplicativo. Segundo número com painel é o plano B.
- O bot fecha qualquer serviço do catálogo com preço definido, grava na agenda e avisa o Marcão.
- Preço, conflito de horário e fechamento são decididos pelo código, não pelo Gemini.
- Ficam para logo depois do piloto: foto, aviso de cliente parado há 2 horas e consultas do Marcão.
- Pausa do bot em três camadas, começando pela automática ao passar a conversa ao Marcão.
- Um número só do bot envia alertas ao número da empresa e recebe comandos do Marcão.
- Sinal conferido pelo Marcão, que confirma com `pago`.
- Lembrete 2 dias antes de cada serviço.
- Agenda no SQLite, com viagens de fora anotadas por mensagem.
- Hospedagem no Railway.
- Uma empresa por instalação na versão 1.
- Perguntas de avaliação ficam em `evals/cases.json`.

## Bloqueios

| O que falta | Quem resolve | O que trava |
|---|---|---|
| Aprovação do catálogo: temporadas, preços em dúvida e horários | Marcão | Uso com clientes |
| Perguntas reais com a resposta certa: 3 de 15 recebidas, nenhuma com resposta | Marcão | Avaliação realista |
| Região dos hotéis mais pedidos | Marcão | M2 |
| Verificação da empresa na Meta | Marcão | Entrada no WhatsApp |
| Requisitos da coexistência, listados no [ADR-002](decisoes/ADR-002.md) | Victor e Marcão | M3 |
| Duração dos serviços, deslocamento, folga e número de carros | Marcão | M2 |
| Prazo do sinal, cancelamento e vaga nos parceiros | Marcão | M4 |
| Número exclusivo do bot e teste de dois números na Gupshup | Victor e Marcão | M4 |

Nada disso trava o M1.

## Próximo passo

Começar a **M1-01**: criar o banco de mensagens em SQLite. A mudança de escopo não altera o M1.
