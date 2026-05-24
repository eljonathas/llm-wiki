---
description: Audita a saúde da wiki (links, contradições, gaps, glossário)
allowed-tools: Read, Write, Edit, Bash(python3 tools/static_lint.py:*), Bash(ls:*), Bash(grep:*), Bash(find ./wiki:*)
---

Leia primeiro `CLAUDE.md`.

Execute a operação **lint**.

## Fluxo

### Etapa 1 — Análise estática (rápida, sem LLM)

Rode:
```bash
python3 tools/static_lint.py
```

Capture a saída. Ela detecta:
- Wikilinks que apontam para arquivos inexistentes
- Frontmatter YAML ausente
- Páginas com corpo < 200 chars
- Siglas usadas em páginas sem entrada no glossário

### Etapa 2 — Análise semântica (requer leitura)

Leia as páginas afetadas e procure por:

- **Contradições** entre páginas (claims que se contradizem)
- **Stale claims** — afirmações que fontes mais novas superaram
- **Páginas órfãs** — sem links de entrada **(ignore esta categoria se a wiki
  tem menos de 10 páginas — ruído inicial)**
- **Conceitos importantes sem página** — termos mencionados em 3+ páginas
  sem página própria
- **Cross-references faltando** — onde uma página deveria linkar outra
- **Lacunas no glossário** — siglas que aparecem mas não foram definidas
- **Gaps temáticos** onde nova fonte ou `/research` ajudaria

### Etapa 3 — Relatório

Gere `wiki/lint-report.md`:

```markdown
---
tipo: lint-report
data: YYYY-MM-DD
total_paginas: N
total_problemas: N
---

# Lint Report — YYYY-MM-DD

## Resumo
Estado geral em 2-3 frases.

## Problemas críticos
(que afetam navegação ou correção da wiki)

## Problemas médios
(saúde da wiki, mas não impedem uso)

## Sugestões de melhoria
- Conceitos a promover (seed → growing)
- Áreas a expandir
- Buscas sugeridas para `/research`
```

### Etapa 4 — Log

Append em `wiki/log.md`:
```
## [YYYY-MM-DD] lint | N problemas encontrados
- estáticos: X | semânticos: Y
- relatório: wiki/lint-report.md
```

Use a data atual real.
