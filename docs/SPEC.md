# SPEC: assistente de WhatsApp da Marcos Turismo

> **Por que este documento existe:** define o que vamos construir e o que fica de fora. Na dúvida sobre uma tarefa, ele decide.

Descreve a versão 1. Hoje existe só o protótipo de terminal. Itens **PENDENTE** ainda precisam de resposta.

## Problema

Quem pede orçamento pelo WhatsApp espera o motorista parar de dirigir. Muitas mensagens repetem as mesmas perguntas ou chegam sem data, voo ou número de pessoas.

## Cliente e usuários

- **Cliente:** Marcos Turismo, transfers e passeios em Porto Seguro (BA), com atendimento feito pelo Marcão.
- **Usuário:** turista que chega pelo site ou pelas redes sociais.
- **Serviços anunciados:** transfer de aeroporto e hotel, transporte privativo, passeios privativos e compartilhados, lancha, quadriciclo, observação de baleias, grupos e eventos.
- **Catálogo com itens e preços:** PENDENTE. Os valores reais nunca entram neste repositório.

## O que o bot faz

- Responde sobre serviços e preços que estão no catálogo.
- Coleta nome, serviço e destino, data, horário, voo, hotel e número de adultos, crianças e bebês, conforme o serviço. Ida e volta contam como duas viagens.
- Mostra um resumo com o preço e pede o aceite do cliente.
- **Fecha a reserva sozinho**, para qualquer serviço do catálogo com preço definido ([ADR-005](decisoes/ADR-005.md)).
- Consulta a agenda antes de fechar e guarda o horário até o sinal ser pago.
- Recusa horário ocupado e pede outro. O mesmo dia pode ter vários serviços, se os horários não se cruzarem.
- Entende texto e áudio.
- Abre o primeiro contato com a saudação aprovada pelo Marcão.
- Avisa o Marcão, em uma conversa no aplicativo que ele já usa ([ADR-006](decisoes/ADR-006.md)), em dois casos: reserva fechada e dúvida que o bot não resolve.
- Lembra o Marcão 2 dias antes de cada serviço.
- Anota viagens que o Marcão combinar por fora.
- Passa para o Marcão os pedidos de desconto, cancelamento, preço "sob consulta" e serviço fora do catálogo.
- Para de responder quando o Marcão assume a conversa, sem depender só do aviso do aplicativo ([ADR-002](decisoes/ADR-002.md)).

**Logo depois do piloto:** entender foto, avisar sobre cliente interessado parado há 2 horas e responder a perguntas do Marcão sobre agenda e histórico.

## O que o bot não faz

- Não fecha sem o aceite claro do cliente, com a agenda indisponível ou com dados faltando.
- Não confirma pagamento nem dispensa o sinal. Quem envia o Pix e confere é o Marcão.
- Não conta a clientes comissões, custos ou dados de outras pessoas.
- Não dá desconto nem negocia.
- Não inventa preço, rota ou horário.
- Não envia chave Pix, dados bancários ou link de pagamento.
- Não finge ser humano nem fala de assuntos fora do turismo da empresa.
- Não responde aos contatos salvos do Marcão. Como identificá-los: PENDENTE.

## Arquitetura

WhatsApp → FastAPI → agente → SQLite e agenda → aviso ao Marcão, no próprio WhatsApp

- **WhatsApp:** API oficial em **coexistência** (bot e aplicativo no mesmo número), pela Gupshup.
- **FastAPI:** recebe as mensagens, confere a assinatura e descarta repetições.
- **Agente:** Python e Gemini, com regras e catálogo no prompt. Sem RAG na versão 1.
- **Regras de fechamento:** o código calcula o preço e confere a agenda. O Gemini conversa, mas não decide.
- **SQLite:** guarda conversas, pedidos, reservas e quem está atendendo.
- **Agenda:** fica no SQLite. Duração de cada serviço: PENDENTE.
- **Canal do Marcão:** um número exclusivo do bot envia alertas e recebe comandos. Número: PENDENTE.
- **Transbordo:** o Marcão responde pelo aplicativo que já usa. O plano B é um segundo número com painel web.
- **Hospedagem:** Railway.
- **Escopo:** uma empresa por instalação, em módulos separados. Atender outros motoristas fica para depois.

## Privacidade (LGPD)

- Coletar só o necessário para o orçamento. Nunca pedir documento ou dados de pagamento.
- Informar que o atendimento é feito por um assistente virtual e apontar o aviso de privacidade. Texto: PENDENTE.
- Apagar conversas após 90 dias. Prazo proposto: PENDENTE.
- Manter o histórico de serviços sem nome e telefone depois desse prazo.
- Atender a pedidos de acesso, correção e exclusão. Canal responsável: PENDENTE.
- Não registrar o conteúdo das mensagens nos logs.
- Manter conversas, preços e chaves fora do Git.
- Conferir como Gemini, WhatsApp e hospedagem tratam os dados: PENDENTE.

## Como saber se funcionou

Metas propostas para um piloto de 2 semanas, com aprovação **PENDENTE**:

- Pelo menos **60%** dos pedidos do catálogo são resolvidos sem ajuda do Marcão.
- **Zero** preço errado.
- **Zero** reserva dupla.
- **Zero** reserva fechada sem aceite do cliente.
- Depois que o Marcão assume, o bot não responde naquela conversa.
