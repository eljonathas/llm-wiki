---
description: Consulta a wiki sintetizando uma resposta com citações
argument-hint: <pergunta>
allowed-tools: Read, Write, Edit, Bash(ls:*), Bash(grep:*)
---

Leia primeiro `CLAUDE.md`.

Execute a operação **query** para responder:

**Pergunta:** $ARGUMENTS

## Fluxo

1. Leia `wiki/index.md` para identificar páginas relevantes.
2. Leia as páginas relevantes (concepts, papers, entities — não os arquivos em `raw/`).
3. Sintetize a resposta:
   - **Direto**, sem padding.
   - **Cite cada claim** com `[[nome-da-página]]`.
   - Formato livre: texto, tabela, lista — o que melhor servir.
4. Se a resposta for valiosa o suficiente para preservar, **pergunte se devo
   salvá-la** como `wiki/queries/<slug>.md`. Se sim:
   - salve com frontmatter de query page (ver CLAUDE.md)
   - atualize `wiki/index.md`
   - append em `wiki/log.md`:
     ```
     ## [YYYY-MM-DD] query | <pergunta>
     - consultou: lista de páginas
     - salva como: wiki/queries/<slug>.md
     ```
5. Se a wiki não cobre o tema:
   - **Diga isso explicitamente.**
   - Sugira rodar `/research <termos>` para descobrir trabalhos novos.
   - Não invente referências.

Use a data atual real.
