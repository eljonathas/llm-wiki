---
description: Busca papers em bases acadêmicas (arXiv, Semantic Scholar, OpenAlex) e registra resultados
argument-hint: <termos-de-busca>
allowed-tools: Read, Write, Edit, Bash(python3 tools/research.py:*), Bash(ls:*), WebFetch(domain:export.arxiv.org), WebFetch(domain:api.semanticscholar.org), WebFetch(domain:api.openalex.org)
---

Leia primeiro `CLAUDE.md`.

Execute a operação **research** para buscar trabalhos sobre: `$ARGUMENTS`

## Fluxo

### Etapa 1 — Refinar a query comigo antes de buscar

**Pare e me pergunte:**

1. **Palavras-chave finais em inglês** (e PT-BR se relevante para o tema)?
   Sugira refinamentos baseado em `$ARGUMENTS` e no `wiki/overview.md`.
2. **Janela temporal** — default últimos 24 meses, mas confirme.
3. **Bases a consultar** — default `arxiv, semantic_scholar, openalex`.
4. **Limite por base** — default 20 resultados.
5. **Filtros extras** — área (ex: `cs.CL`, `cs.LG`), autor específico, mínimo
   de citações?

Espere minha resposta.

### Etapa 2 — Executar a busca

Rode:
```bash
python3 tools/research.py --query "<query refinada>" \
                          --bases <bases> \
                          --desde <YYYY-MM> \
                          --limite <N> \
                          --output wiki/research/<YYYY-MM-DD>-<slug>.md
```

O script:
- consulta cada base API
- deduplica por DOI/título normalizado
- enriquece com TLDR do Semantic Scholar quando disponível
- ordena por relevância + citações
- grava o log de pesquisa estruturado em `wiki/research/`

### Etapa 3 — Apresentar e curar

Leia o arquivo gerado. Apresente os top 5–10 resultados com:
- Título, autores, ano, venue
- TLDR ou primeiras 2 frases do abstract
- Citation count
- **Por que parece relevante** dado o `wiki/overview.md`

**Pergunte quais ingerir.** Para cada aprovado, se há PDF aberto disponível
(`open_access_pdf_url` no JSON), oriente o usuário a baixar manualmente para
`raw/` e depois rodar `/ingest`.

### Etapa 4 — Atualizar o log da pesquisa

O arquivo em `wiki/research/<data>-<slug>.md` é o **registro auditável da busca**.
Após a curadoria, atualize-o com uma seção final:

```markdown
## Curadoria

**Aprovados para ingest:**
- [ID-1] Autores (Ano) — Título — motivo
- [ID-2] ...

**Rejeitados com motivo:**
- [ID-3] Autores (Ano) — fora de escopo / metodologia fraca / etc.

**Ainda em avaliação:**
- [ID-4] precisa ler abstract completo
```

Este registro **vai virar a seção de metodologia de revisão de literatura do
seu paper futuro** — trate-o com esse rigor. Em um paper acadêmico, você
escreve algo como: "Em DD/MM/AAAA, executamos busca nas bases X, Y e Z com a
string [...], obtendo N resultados, dos quais M atendiam aos critérios de
inclusão." É exatamente o que este log captura.

### Etapa 5 — Append no log principal

```
## [YYYY-MM-DD] research | <query refinada> — N resultados, M aprovados
- bases: arxiv, semantic_scholar, openalex
- log: wiki/research/<YYYY-MM-DD>-<slug>.md
```

Use a data atual real.
