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
- Coleta nome, serviço e destino, data, horário, voo, hotel e número de pessoas, conforme o serviço.
- Resume o pedido como **pré-cadastrado**, para o Marcão confirmar.
- Entende texto, áudio e foto.
- Avisa o Marcão quando um pedido está completo ou precisa dele.
- Para de responder quando o Marcão assume a conversa, sem depender só do aviso do aplicativo ([ADR-002](decisoes/ADR-002.md)).

## O que o bot não faz

- Não confirma reserva nem disponibilidade.
- Não dá desconto nem negocia.
- Não inventa preço, rota ou horário.
- Não envia chave Pix, dados bancários ou link de pagamento.
- Não finge ser humano nem fala de assuntos fora do turismo da empresa.
- Não responde aos contatos salvos do Marcão. Como identificá-los: PENDENTE.

## Arquitetura

WhatsApp → FastAPI → agente → SQLite → Marcão, no próprio WhatsApp

- **WhatsApp:** API oficial em **coexistência** (bot e aplicativo no mesmo número), pela Gupshup.
- **FastAPI:** recebe as mensagens, confere a assinatura e descarta repetições.
- **Agente:** Python e Gemini, com regras e catálogo no prompt. Sem RAG na versão 1.
- **SQLite:** guarda conversas, pedidos e quem está atendendo.
- **Transbordo:** o Marcão responde pelo aplicativo que já usa. O plano B é um segundo número com painel web.
- **Hospedagem:** Railway.
- **Escopo:** uma empresa por instalação, em módulos separados. Atender outros motoristas fica para depois.

## Privacidade (LGPD)

- Coletar só o necessário para o orçamento. Nunca pedir documento ou dados de pagamento.
- Informar que o atendimento é feito por um assistente virtual e apontar o aviso de privacidade. Texto: PENDENTE.
- Apagar conversas após 90 dias. Prazo proposto: PENDENTE.
- Atender a pedidos de acesso, correção e exclusão. Canal responsável: PENDENTE.
- Não registrar o conteúdo das mensagens nos logs.
- Manter conversas, preços e chaves fora do Git.
- Conferir como Gemini, WhatsApp e hospedagem tratam os dados: PENDENTE.

## Como saber se funcionou

Metas propostas para um piloto de 2 semanas, com aprovação **PENDENTE**:

- Pelo menos **60%** dos pedidos chegam com os dados completos sem ajuda do Marcão.
- **Zero** preço inventado.
- **Zero** reserva confirmada pelo bot.
- Depois que o Marcão assume, o bot não responde naquela conversa.
