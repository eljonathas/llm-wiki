# LLM Wiki

Uma instanciação do padrão **LLM Wiki** de Andrej Karpathy
([gist original](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)),
configurada para o **Claude Code** e estendida com busca em bases acadêmicas
e glossário.

A premissa: em vez de RAG redescobrir conhecimento a cada pergunta, o LLM
mantém uma **wiki persistente e cumulativa**. Você cura as fontes; o LLM faz
o resto — síntese, cross-references, manutenção.

> Obsidian é a IDE. O LLM é o programador. A wiki é o codebase.

---

## Setup

### 1. Instale o Claude Code

```bash
npm install -g @anthropic-ai/claude-code
```

### 2. Configure seu e-mail no `.claude/settings.json`

Abra `.claude/settings.json` e troque `set-your-email@example.com` pelo seu
e-mail real (acadêmico de preferência). As APIs de bases acadêmicas oferecem
prioridade quando você se identifica.

### 3. Abra a pasta como vault no Obsidian

`File → Open Vault → selecione esta pasta`. Pastas começando com `.` (como
`.claude/`) ficam ocultas no Obsidian por padrão.

### 4. Inicie o Claude Code na raiz do projeto

```bash
cd este-diretório
claude
```

O Claude lê `CLAUDE.md` automaticamente — é o schema da wiki. O arquivo
`.claude/settings.json` configura permissões scoped (o Claude pode ler tudo,
escrever só em `wiki/` e `raw/`, e usar tools específicas).

---

## Uso

Quatro slash commands.

| Comando | O que faz |
|---|---|
| `/ingest <arquivo>` | Lê fonte em `raw/`, **discute takeaways com você**, então escreve as páginas |
| `/query <pergunta>` | Sintetiza resposta da wiki; opcionalmente arquiva como página |
| `/lint` | Audita wiki: links, contradições, gaps, glossário |
| `/research <termos>` | Busca em arXiv, Semantic Scholar, OpenAlex e registra log auditável |

### Exemplo de sessão completa

```bash
# 1. Descobrir trabalhos novos sobre um tema
claude
> /research mechanistic interpretability multilingual transformers

# Claude refina query comigo, executa busca, apresenta top 10.
# Eu aprovo 3 papers para ingest.

# 2. Baixar PDFs aprovados para raw/ (manualmente — segurança)

# 3. Ingerir cada um
> /ingest raw/anwar-2024-foundational-challenges.pdf

# Claude discute takeaways, eu oriento, ele escreve 8 páginas em uma passada.

# 4. Perguntar
> /query Quais limitações de SAEs aparecem nos papers ingeridos?

# 5. Auditar periodicamente
> /lint
```

---

## Estrutura

```
.claude/
  commands/         ← Slash commands (/ingest, /query, /lint, /research)
  settings.json     ← Permissões scoped e variáveis de ambiente
raw/                ← Suas fontes brutas — o LLM lê, nunca edita
wiki/
  papers/           ← Uma página por fonte ingerida
  concepts/         ← Conceitos abstratos
  entities/         ← Pessoas, empresas, ferramentas, modelos, datasets
  queries/          ← Respostas arquivadas
  research/         ← Logs auditáveis de buscas em bases acadêmicas
  index.md          ← Catálogo (content-oriented)
  overview.md       ← Síntese de alto nível
  glossary.md       ← Siglas e termos técnicos
  log.md            ← Cronológico, append-only, grep-friendly
tools/
  research.py       ← Busca em arXiv/Semantic Scholar/OpenAlex
  static_lint.py    ← Checagens rápidas sem LLM (inclui siglas faltando)
docs/
  research-bases.md ← Documentação das bases acadêmicas + como citar no paper
CLAUDE.md           ← Schema completo (o "código" da wiki)
README.md           ← Este arquivo
```

---

## O que o `/research` te dá para o paper

Cada vez que você roda `/research`, é gerado um arquivo em `wiki/research/`
com:

- **Query exata** usada
- **Timestamp** com timezone
- **Bases consultadas** e janela temporal
- **Resultados completos** (não só top N): título, autores, ano, venue, DOI,
  arXiv ID, OpenAlex ID, abstract, TLDR (Semantic Scholar), citation count,
  link PDF aberto quando disponível
- **Curadoria explícita**: quais foram aprovados, rejeitados e por quê

Esses arquivos são **evidência primária para a seção de Metodologia** do seu
paper acadêmico. Eles atendem ao critério PRISMA de reprodutibilidade: outro
pesquisador pode rodar a mesma busca, com os mesmos parâmetros, e auditar
suas decisões de inclusão/exclusão.

Veja `docs/research-bases.md` para o texto sugerido de como citar essa
metodologia no paper.

---

## Dicas operacionais

### Obsidian Web Clipper
Extensão de navegador que converte páginas web em markdown direto pro vault.
Forma mais rápida de popular `raw/` com artigos e blog posts.
👉 [obsidian.md/clipper](https://obsidian.md/clipper)

### Graph view
A melhor forma de ver a saúde da wiki — quais páginas são hubs, quais estão
isoladas. `Cmd/Ctrl+G` no Obsidian.

### Git
A wiki é só markdown. `git init` e você ganha versionamento, branches e
backup remoto de graça.

### Dataview (plugin Obsidian)
Roda queries SQL-like sobre o frontmatter YAML. Combina muito bem com o
schema desta wiki (campos `tipo`, `tags`, `maturidade`). Exemplo:

````
```dataview
TABLE titulo, ano, venue
FROM "wiki/papers"
WHERE ano >= 2024
SORT ano DESC
```
````

### qmd (quando a wiki crescer)
Em escala moderada (~hundreds de páginas), `index.md` é suficiente. Acima
disso, considere [qmd](https://github.com/tobi/qmd) — search local com BM25
+ vector + reranking, disponível como CLI e MCP server.

---

## Por que isso funciona

A parte chata de manter uma base de conhecimento não é ler ou pensar — é
a **manutenção burocrática**. Atualizar cross-references, manter resumos em
dia, notar quando dados novos contradizem alegações antigas, sincronizar o
glossário.

Humanos abandonam wikis porque essa manutenção cresce mais rápido que o valor.
LLMs não cansam, não esquecem de atualizar uma referência, e podem tocar 15
arquivos numa única passada.

Seu trabalho: curar fontes (incluindo descobrir novas com `/research`),
dirigir a análise, fazer boas perguntas.

O trabalho do LLM: todo o resto.

---

## Créditos

- **Padrão original:** [Andrej Karpathy — llm-wiki gist](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)
- **APIs acadêmicas:**
  [arXiv](https://info.arxiv.org/help/api/),
  [Semantic Scholar](https://api.semanticscholar.org/api-docs/graph),
  [OpenAlex](https://docs.openalex.org/)
- **Inspiração conceitual:** Vannevar Bush — Memex (1945)
