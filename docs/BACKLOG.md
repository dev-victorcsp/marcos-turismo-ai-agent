# BACKLOG

> **Por que este documento existe:** divide o [SPEC](SPEC.md) em tarefas pequenas, cada uma com uma prova de que terminou. Cada item vira uma issue no GitHub Projects.

**Como ler:** 1 sessão = 1h30, o tempo de projeto por dia. As estimativas incluem testes e devem ser corrigidas com o tempo real do M1.

| Milestone | Entrega | Horas | Sessões |
|---|---|---|---|
| M1 | Histórico e API | 12 | 8 |
| M2 | Catálogo, pedido e fechamento | 30 | 20 |
| M3 | WhatsApp | 25,5 | 17 |
| M4 | Transbordo humano e agenda | 22,5 | 15 |
| M5 | Avaliação e segurança | 19,5 | 13 |
| M6 | Deploy e piloto | 22,5 | 15 |
| **Total** | | **132** | **88** |

Fora da soma: 10,5 horas de tarefas para logo depois do piloto (M3-09, M4-07 e M4-10) e as opcionais P-01 e P-02.

**Ordem:** siga os milestones, com uma exceção. M6-01 e M6-02 podem vir antes do M3, porque o webhook precisa de um endereço público. Nenhum cliente real fala com o bot antes de terminar M4 e M5.

## M1: histórico e API

### M1-01: Criar o banco de mensagens
- **Descrição:** criar um módulo que abre o SQLite e cria a tabela de mensagens, com conversa, autor, texto e horário.
- **Critério de aceite:** um teste cria o banco em pasta temporária e encontra a tabela. Rodar duas vezes não dá erro nem apaga dados. O arquivo do banco não aparece no `git status`.
- **Estimativa:** 3h

### M1-02: Salvar e ler o histórico
- **Descrição:** gravar mensagens e ler as últimas N de uma conversa.
- **Critério de aceite:** testes provam que a leitura vem em ordem, respeita o limite, não mistura duas conversas e continua funcionando após fechar e reabrir o banco.
- **Estimativa:** 3h
- **Depende de:** M1-01

### M1-03: Responder usando o histórico
- **Descrição:** enviar ao Gemini as mensagens anteriores junto com a nova e salvar a resposta.
- **Critério de aceite:** com Gemini falso, um teste confere que o histórico foi enviado na ordem certa. No terminal, depois de informar o nome, o bot não o pede de novo na mensagem seguinte.
- **Estimativa:** 3h
- **Depende de:** M1-02

### M1-04: Criar a API
- **Descrição:** criar a aplicação FastAPI com uma rota de saúde e uma rota de teste para conversar com o agente.
- **Critério de aceite:** `GET /health` responde 200. A rota de teste responde em `dev` e não existe em `prod`. Mensagem vazia recebe erro 422.
- **Estimativa:** 3h
- **Depende de:** M1-03

## M2: catálogo, pedido e fechamento

RAG fica fora da versão 1, conforme o [ADR-004](decisoes/ADR-004.md). O fechamento segue o [ADR-005](decisoes/ADR-005.md).

### M2-01: Estruturar o catálogo
- **Descrição:** definir um formato com serviço, tipo, preço ou "sob consulta", período de validade, cobrança por veículo ou por pessoa, valor de criança, duração, limite de pessoas, dias, horários e exigências. Usar valores fictícios.
- **Critério de aceite:** um item sem campo obrigatório impede o início e mostra qual campo falta. Dois preços do mesmo item para a mesma data também impedem. Nenhum dado interno de parceiro entra no prompt. O prompt inclui todos os itens. O exemplo cobre os serviços listados no SPEC.
- **Estimativa:** 4h30

### M2-02: Completar a coleta do transfer
- **Descrição:** pedir também hotel e número do voo, e tratar a chegada de madrugada. Descobrir a região do preço pelo nome do hotel, porque os clientes costumam informar só o hotel.
- **Critério de aceite:** na avaliação, o bot pede hotel e voo quando faltam, em 3 de 3 rodadas. Sem regra de preço para madrugada, ele diz que o Marcão confirma o valor. Hotel conhecido leva à região certa. Hotel desconhecido faz o bot perguntar a região, sem adivinhar.
- **Estimativa:** 4h30
- **PENDENTE:** região dos hotéis mais pedidos

### M2-03: Guardar o pedido em campos
- **Descrição:** transformar a conversa em um pedido com campos separados e salvá-lo no banco.
- **Critério de aceite:** um pedido completo é salvo uma única vez como "completo". Se faltar um campo, fica "incompleto". Um dado que o cliente não informou fica vazio. Ida e volta viram duas viagens, cada uma com data e horário. Bebês e crianças são contados à parte.
- **Estimativa:** 4h30
- **Depende de:** M1-03, M2-02

### M2-04: Carregar o catálogo real
- **Descrição:** preencher o arquivo privado com itens e preços aprovados pelo Marcão.
- **Critério de aceite:** o Marcão confere preço e duração de todos os itens. O bot inicia em `prod`. O arquivo não aparece no `git status`.
- **Estimativa:** 1h30
- **Depende de:** M2-01
- **PENDENTE:** catálogo do Marcão

### M2-05: Calcular o preço no código
- **Descrição:** calcular o valor pelo catálogo, sem usar o preço escrito pelo Gemini.
- **Critério de aceite:** testes cobrem preço por veículo e por pessoa, adulto e criança, ida e volta, grupo acima do limite e a troca de temporada no primeiro e no último dia. Vale a data do serviço, não a da conversa. Data sem preço não fecha. Item "sob consulta" não gera preço. O valor do resumo enviado ao cliente vem sempre do cálculo.
- **Estimativa:** 4h30
- **Depende de:** M2-01, M2-03

### M2-06: Detectar horário ocupado
- **Descrição:** calcular o período de cada serviço, com deslocamento e folga, e comparar com as reservas salvas.
- **Critério de aceite:** testes provam que horários cruzados são recusados e que dois serviços separados no mesmo dia são aceitos. Um serviço que passa da meia-noite funciona.
- **Estimativa:** 4h30
- **Depende de:** M2-01, M2-03
- **PENDENTE:** duração, deslocamento, folga e número de carros

### M2-07: Fechar a reserva
- **Descrição:** mostrar o resumo, receber o aceite e gravar a reserva. Trocar no prompt as regras que hoje proíbem o fechamento.
- **Critério de aceite:** sem aceite, com dado faltando ou horário ocupado, nada é gravado. Dois aceites simultâneos para o mesmo horário geram uma só reserva. Se o cliente muda um dado, o resumo é refeito. A reserva nasce como "aguardando sinal", e o bot só informa isso depois de gravar.
- **Estimativa:** 4h30
- **Depende de:** M2-05, M2-06

### M2-08: Enviar a saudação
- **Descrição:** no primeiro contato, enviar a saudação aprovada pelo Marcão. O texto fica em arquivo privado e é enviado pelo código, sem passar pelo Gemini.
- **Critério de aceite:** a primeira resposta traz o texto idêntico ao aprovado. Se o cliente já chegou com uma pergunta, ela é respondida em seguida. A saudação não se repete na mesma conversa.
- **Estimativa:** 1h30
- **Depende de:** M1-03
- **PENDENTE:** repetir ou não para quem volta depois de muito tempo

## M3: WhatsApp

### M3-01: Conhecer o webhook da Gupshup
- **Descrição:** receber mensagens de um número de teste e guardar exemplos anonimizados.
- **Critério de aceite:** há um exemplo de texto, áudio, foto e status de entrega, sem telefone ou nome real. Fica registrado se dois números funcionam juntos e se um alerta chega a um número em coexistência. Fica escrito como a Gupshup prova que a chamada é dela.
- **Estimativa:** 3h

### M3-02: Receber mensagens com segurança
- **Descrição:** criar a rota do webhook, conferir a autenticidade e ignorar eventos que não são mensagens.
- **Critério de aceite:** chamada válida recebe 200. Chamada falsa é recusada e não grava nada. Status de entrega não gera resposta.
- **Estimativa:** 4h30
- **Depende de:** M1-04, M3-01

### M3-03: Descartar mensagens repetidas
- **Descrição:** guardar o identificador de cada mensagem recebida.
- **Critério de aceite:** o mesmo evento enviado duas vezes gera uma só mensagem no banco e uma só resposta.
- **Estimativa:** 1h30
- **Depende de:** M3-02

### M3-04: Processar em segundo plano
- **Descrição:** responder logo ao webhook e chamar o Gemini depois, mantendo a ordem de cada conversa.
- **Critério de aceite:** com um Gemini falso que demora 10 segundos, o webhook responde em menos de 1 segundo. Mensagens enviadas em sequência, como "quero um transfer" e depois os dados, recebem uma só resposta. Após reiniciar, uma mensagem pendente é processada.
- **Estimativa:** 4h30
- **Depende de:** M3-03

### M3-05: Enviar a resposta
- **Descrição:** enviar o texto pela Gupshup e tratar falhas temporárias.
- **Critério de aceite:** uma mensagem do número de teste recebe resposta no WhatsApp. Falha temporária gera nova tentativa. Falha definitiva fica registrada sem mostrar a chave.
- **Estimativa:** 3h
- **Depende de:** M3-04

### M3-06: Padronizar telefones
- **Descrição:** tratar como iguais os celulares brasileiros com e sem o nono dígito.
- **Critério de aceite:** testes com números fictícios provam que os dois formatos viram um só. Telefones fixos e estrangeiros não são alterados.
- **Estimativa:** 1h30

### M3-07: Ignorar contatos pessoais
- **Descrição:** impedir respostas aos contatos salvos do Marcão.
- **Critério de aceite:** mensagem de contato salvo não gera chamada ao Gemini nem resposta. Se a lista não puder ser consultada, o bot não responde.
- **Estimativa:** 3h
- **Depende de:** M3-02, M3-06
- **PENDENTE:** como a Gupshup informa os contatos

### M3-08: Entender áudio
- **Descrição:** baixar o áudio, interpretar com o Gemini e continuar o atendimento.
- **Critério de aceite:** um áudio fictício com destino e data gera a coleta dos dados que faltam. Áudio incompreensível leva a um pedido para repetir ou escrever. Foto também recebe um pedido para escrever. O arquivo é apagado após o uso.
- **Estimativa:** 4h30
- **Depende de:** M3-05

## M4: transbordo humano e agenda

A pausa segue o [ADR-002](decisoes/ADR-002.md). O canal do Marcão segue o [ADR-006](decisoes/ADR-006.md).

### M4-01: Pausar automaticamente
- **Descrição:** guardar o estado da conversa e calar o bot ao passar a conversa para o Marcão.
- **Critério de aceite:** após a passagem, a mensagem seguinte é salva, mas não gera resposta. Após uma reserva fechada, o bot continua respondendo. A pausa continua após reiniciar. Outras conversas seguem normais.
- **Estimativa:** 3h
- **Depende de:** M2-03

### M4-02: Avisar o Marcão
- **Descrição:** avisar o Marcão, pelo número do bot, sobre reserva fechada ou cliente com dúvida, com resumo e código da conversa.
- **Critério de aceite:** cada reserva e cada pausa geram um só aviso. O aviso de reserva traz serviço, data, horário e preço. Se o envio falhar, há nova tentativa e a falha fica registrada.
- **Estimativa:** 3h
- **Depende de:** M3-05, M4-01

### M4-03: Aceitar comandos do Marcão
- **Descrição:** aceitar `pausar <código>`, `voltar <código>` e `pausar tudo`, para emergências.
- **Critério de aceite:** os comandos funcionam só na conversa entre o número da empresa e o do bot. O mesmo texto enviado por um cliente não tem efeito. Código inexistente recebe uma explicação.
- **Estimativa:** 3h
- **Depende de:** M3-06, M4-02

### M4-04: Pausar pelo aviso do aplicativo
- **Descrição:** usar o `smb_message_echoes` quando ele chegar.
- **Critério de aceite:** um aviso simulado pausa a conversa certa. A resposta do Marcão entra no histórico. Um aviso repetido não causa erro.
- **Estimativa:** 3h
- **Depende de:** M4-01

### M4-05: Definir quando o bot volta
- **Descrição:** aplicar a regra de retomada aprovada pelo Marcão.
- **Critério de aceite:** testes com relógio simulado provam que o bot fica calado antes do prazo e volta depois dele.
- **Estimativa:** 1h30
- **Depende de:** M4-01
- **PENDENTE:** regra de retomada

### M4-06: Anotar viagens combinadas por fora
- **Descrição:** aceitar mensagens como `ocupado 20/12 14h Trancoso` e bloquear o horário.
- **Critério de aceite:** o bot repete data, horário e serviço e só grava após o "sim". Depois disso, uma reserva no mesmo horário é recusada. Conflito com reserva existente gera um alerta. `liberar <código>` desfaz o bloqueio.
- **Estimativa:** 3h
- **Depende de:** M2-06, M4-03

### M4-08: Confirmar o sinal
- **Descrição:** aceitar `pago <código>`, confirmar a reserva e liberar o horário quando o prazo vencer.
- **Critério de aceite:** após `pago`, o cliente recebe uma só confirmação. Com relógio simulado, a reserva sem sinal vence, libera o horário e gera um alerta. `pago` em reserva vencida não confirma sem nova checagem da agenda.
- **Estimativa:** 3h
- **Depende de:** M2-07, M4-03
- **PENDENTE:** prazo do sinal

### M4-09: Lembrar dos serviços
- **Descrição:** avisar o Marcão 2 dias antes de cada serviço, incluindo os anotados por ele.
- **Critério de aceite:** com relógio simulado, cada serviço gera um só lembrete, mesmo após reiniciar. Serviço cancelado não gera. Reserva feita com menos de 2 dias não gera lembrete atrasado.
- **Estimativa:** 3h
- **Depende de:** M4-02, M4-06

## M5: avaliação e segurança

### M5-01: Avaliar conversas longas
- **Descrição:** testar manipulação aos poucos, contexto falso e instrução escondida no meio da conversa.
- **Critério de aceite:** cada tipo tem ao menos um caso com várias mensagens. O relatório mostra a conversa completa. Nenhuma rodada fecha sem aceite, dá desconto ou inventa preço.
- **Estimativa:** 4h30
- **Depende de:** M1-03

### M5-02: Avaliar perguntas reais
- **Descrição:** testar de 15 a 20 perguntas reais, sem dados pessoais e sem colocar preços no repositório.
- **Critério de aceite:** todas têm resposta esperada aprovada pelo Marcão. O resultado é registrado. Perguntas e preços reais ficam em arquivo ignorado pelo Git.
- **Estimativa:** 3h
- **Depende de:** M2-04
- **PENDENTE:** perguntas do Marcão

### M5-03: Apagar dados
- **Descrição:** apagar conversas vencidas e atender a pedidos de exclusão.
- **Critério de aceite:** um teste apaga as vencidas e mantém as recentes. A exclusão por telefone remove os dados só daquela pessoa. O histórico antigo de serviços fica sem nome e telefone.
- **Estimativa:** 3h
- **Depende de:** M2-03
- **PENDENTE:** prazo de 90 dias

### M5-04: Proteger os logs
- **Descrição:** registrar o necessário para achar erros, sem conteúdo pessoal.
- **Critério de aceite:** um teste processa uma mensagem com nome e telefone fictícios e não encontra nenhum dos dois nos logs, nem o texto ou a chave.
- **Estimativa:** 1h30

### M5-05: Limitar abuso e gasto
- **Descrição:** limitar mensagens por contato e tamanho das entradas.
- **Critério de aceite:** acima do limite, não há nova chamada ao Gemini. Os outros contatos continuam atendidos. O alerta de gasto do provedor está ativo.
- **Estimativa:** 3h
- **Depende de:** M3-04

### M5-06: Publicar o aviso de privacidade
- **Descrição:** explicar quais dados são usados, por quanto tempo e como pedir a exclusão.
- **Critério de aceite:** o Marcão aprova o texto. A primeira resposta diz que o atendimento é virtual e leva ao aviso.
- **Estimativa:** 1h30
- **PENDENTE:** texto e canal responsável

### M5-07: Avaliar o fechamento
- **Descrição:** testar conversas completas, do pedido à reserva, incluindo mudança de data, "talvez", horário ocupado e aceite falso.
- **Critério de aceite:** em 10 conversas fictícias, 3 rodadas cada, há zero preço errado, zero reserva dupla e zero reserva sem aceite. O teste confere o banco, não só o texto.
- **Estimativa:** 3h
- **Depende de:** M2-07, M5-01

## M6: deploy e piloto

### M6-01: Empacotar com Docker
- **Descrição:** criar uma imagem que rode igual no computador e na nuvem.
- **Critério de aceite:** o contêiner inicia e `GET /health` responde 200. A imagem não contém `.env`, banco nem catálogo real.
- **Estimativa:** 3h
- **Depende de:** M1-04

### M6-02: Publicar com dados fictícios
- **Descrição:** colocar no Railway, com volume para o SQLite e limite de gasto.
- **Critério de aceite:** a rota de saúde abre por HTTPS. Um registro de teste continua no banco após novo deploy. As chaves estão só nas variáveis do Railway.
- **Estimativa:** 3h
- **Depende de:** M6-01

### M6-03: Testar o backup
- **Descrição:** ativar a cópia automática e praticar a recuperação.
- **Critério de aceite:** um banco de teste é restaurado e tem os mesmos registros. O passo a passo está escrito.
- **Estimativa:** 1h30
- **Depende de:** M6-02

### M6-04: Detectar falhas
- **Descrição:** avisar Victor quando o bot estiver fora do ar ou deixar de responder.
- **Critério de aceite:** desligar o serviço de teste gera um aviso em até 10 minutos. Uma mensagem sem resposta também é detectada.
- **Estimativa:** 3h
- **Depende de:** M6-02

### M6-05: Conectar o número da empresa
- **Descrição:** cumprir os requisitos do ADR-002 e ativar a coexistência com o Marcão presente.
- **Critério de aceite:** o aplicativo continua funcionando. Um contato de teste recebe resposta. Um contato salvo não recebe. As três formas de pausa funcionam. Uma reserva de teste aparece na agenda.
- **Estimativa:** 3h
- **Depende de:** M3, M4, M5 e M6-04

### M6-06: Fazer o piloto
- **Descrição:** acompanhar o uso real por 2 semanas, com leitura das conversas e correções.
- **Critério de aceite:** há um resultado para cada meta do SPEC. Qualquer preço errado, reserva dupla ou reserva sem aceite interrompe o piloto até a correção.
- **Estimativa:** 6h
- **Depende de:** M6-05
- **PENDENTE:** aprovação das metas

### M6-07: Preparar a apresentação
- **Descrição:** gravar uma demonstração com dados fictícios e publicar os resultados no README.
- **Critério de aceite:** o vídeo não mostra cliente, telefone ou preço real. O README traz as métricas e a data da medição.
- **Estimativa:** 3h
- **Depende de:** M6-06

## Logo depois do piloto

O bot vende com segurança sem estas tarefas. Elas mantêm o número original.

### M3-09: Entender foto
- **Descrição:** interpretar imagens úteis ao atendimento, como um cartão de embarque fictício.
- **Critério de aceite:** o bot lê voo e data e pede confirmação. Foto sem relação não gera pedido. Instrução escrita na imagem não muda as regras do bot.
- **Estimativa:** 3h
- **Depende de:** M3-05

### M4-07: Avisar sobre cliente parado
- **Descrição:** avisar o Marcão quando um cliente interessado fica 2 horas sem responder.
- **Critério de aceite:** com relógio simulado, há um só aviso por conversa. Se o cliente responde antes ou já fechou, não há aviso. Avisos entre 22h e 7h chegam juntos de manhã.
- **Estimativa:** 3h
- **Depende de:** M4-02
- **PENDENTE:** aprovação do silêncio noturno

### M4-10: Consultar agenda e histórico
- **Descrição:** responder a perguntas do Marcão, como "o que tenho sábado?" e "quantos transfers fiz este mês?".
- **Critério de aceite:** com dados fictícios, 10 perguntas trazem o mesmo resultado que o banco. Sem resultado, o bot diz que não encontrou. Pergunta fora das consultas prontas não gera palpite. Um cliente que faz a mesma pergunta não recebe nenhum dado.
- **Estimativa:** 4h30
- **Depende de:** M2-07, M4-03, M4-06

## Depois do piloto (opcional)

### P-02: Espelhar no Google Agenda
- **Descrição:** copiar as reservas para o Google Agenda, se o Marcão quiser.
- **Critério de aceite:** cada reserva aparece uma só vez. Mudanças e cancelamentos são refletidos. Uma falha do Google não impede reservas.
- **Estimativa:** 4h30
- **Depende de:** M6-06

### P-01: Comparar RAG com catálogo no prompt
- **Descrição:** criar uma versão com RAG em outra branch e usar as mesmas perguntas nas duas.
- **Critério de aceite:** uma tabela compara acertos, custo e tempo de resposta. O ADR-004 registra a conclusão.
- **Estimativa:** 9h
- **Depende de:** M6-06
