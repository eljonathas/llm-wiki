---
description: Ingere uma nova fonte de raw/ na wiki, com discussão de takeaways antes de escrever
argument-hint: <caminho-do-arquivo-em-raw>
allowed-tools: Read, Write, Edit, Bash(ls:*), Bash(find ./wiki:*), Bash(grep:*)
---

Leia primeiro `CLAUDE.md` para entender as regras do schema desta wiki.

Agora execute a operação **ingest** sobre: `$ARGUMENTS`

## Fluxo (definido em CLAUDE.md)

1. Leia o arquivo em `$ARGUMENTS` completamente.
2. Leia `wiki/index.md` e `wiki/overview.md` para o estado atual.
3. Liste `wiki/papers/`, `wiki/concepts/`, `wiki/entities/` para saber o que já existe.

4. **PARE e discuta comigo os takeaways** antes de escrever qualquer coisa:

   - **Tese central:** uma frase
   - **Contribuições principais:** 3 bullets
   - **Conceitos novos:** lista para a wiki
   - **Entidades novas:** lista para a wiki
   - **Siglas novas:** lista para `wiki/glossary.md`
   - **O que contradiz ou reforça a wiki atual:** específico
   - **Pergunta para mim:** o que enfatizar?

   **Espere minha resposta.**

5. **Após minha resposta**, escreva em uma passada:
   - `wiki/papers/<slug>.md` — paper page completa
   - `wiki/concepts/<slug>.md` — criar ou atualizar para cada conceito
   - `wiki/entities/<slug>.md` — criar ou atualizar para cada entidade
   - `wiki/index.md` — adicionar novas entradas
   - `wiki/overview.md` — atualizar se a fonte muda materialmente a síntese
   - `wiki/glossary.md` — adicionar siglas novas (ordem alfabética)
   - `wiki/log.md` — append no formato:
     ```
     ## [YYYY-MM-DD] ingest | Autores (Ano) — Título
     - criou: lista
     - atualizou: lista
     - glossário: +SIGLA1, +SIGLA2
     ```

Use a data atual real (não YYYY-MM-DD literal).
