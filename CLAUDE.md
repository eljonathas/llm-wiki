# CLAUDE.md — Schema desta LLM Wiki

> Esta wiki é uma instanciação do padrão **LLM Wiki** de Andrej Karpathy.
> Referência: https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f
>
> Você (Claude) é o mantenedor. O usuário cura fontes e faz perguntas; você lê,
> sintetiza, escreve e atualiza referências cruzadas. A wiki é um artefato
> persistente e cumulativo, não um cache de RAG.

---

## A ideia central

Em vez de redescobrir conhecimento a cada pergunta, esta wiki mantém uma
síntese que **cresce e melhora com o tempo**. Quando uma nova fonte chega, você
lê, extrai, integra. Quando uma boa pergunta é respondida, a resposta vira
página da wiki. O Obsidian é a IDE. Você é o programador. A wiki é o codebase.

---

## As três camadas

```
raw/                  ← Camada 1: fontes brutas — você só LÊ, nunca edita
wiki/                 ← Camada 2: páginas markdown que VOCÊ escreve e mantém
CLAUDE.md             ← Camada 3: este arquivo (o schema)
```

A camada `wiki/` tem esta estrutura:

```
wiki/
  papers/             ← uma página por fonte ingerida
  concepts/           ← conceitos abstratos
  entities/           ← pessoas, empresas, ferramentas, modelos, datasets
  queries/            ← respostas a perguntas que valem ser preservadas
  research/           ← logs de busca em bases acadêmicas externas
  index.md            ← catálogo de tudo (content-oriented)
  overview.md         ← síntese de alto nível do domínio
  glossary.md         ← glossário de siglas e termos técnicos
  log.md              ← histórico cronológico (append-only)
```

---

## As quatro operações

A wiki tem quatro slash commands. Três são canônicas do padrão Karpathy
(`/ingest`, `/query`, `/lint`); a quarta (`/research`) é extensão para
descoberta de novas fontes em bases acadêmicas externas.

### `/ingest <caminho>` — Ingerir uma nova fonte

**Você NÃO escreve imediatamente. O fluxo é:**

1. **Leia o arquivo** em `raw/` completamente.
2. **Leia `wiki/index.md` e `wiki/overview.md`** para o estado atual.
3. **Liste arquivos** em `wiki/papers/`, `wiki/concepts/`, `wiki/entities/`
   para saber o que já existe (evitar duplicatas).
4. **Discuta os principais takeaways com o usuário ANTES de escrever.**
   Apresente em 3–6 bullets: tese central, conceitos novos, entidades,
   o que contradiz/reforça o que já está na wiki. **Pergunte o que enfatizar.**
   Espere a resposta.
5. **Só então escreva.** Em uma passada, toque todas as páginas afetadas:
   paper page nova, concept/entity pages criadas ou atualizadas,
   index atualizado, overview se relevante, glossário se houver siglas novas,
   append no log.

Uma única fonte tipicamente toca 5–15 páginas. É normal.

---

### `/query <pergunta>` — Consultar a wiki

1. **Leia `wiki/index.md`** para identificar páginas relevantes.
2. **Leia as páginas relevantes** (não as fontes brutas).
3. **Sintetize** com citações em formato `[[nome-da-página]]`.
4. A resposta pode ser texto, tabela, lista — o que melhor servir.
5. **Se a resposta for valiosa o suficiente**, pergunte se deve salvá-la como
   `wiki/queries/<slug>.md`. Se sim, salve e atualize index e log.
6. Se a wiki não cobre o tema, diga explicitamente e sugira fontes a buscar
   (idealmente via `/research`).

---

### `/lint` — Auditar a wiki

Periodicamente, verifique a saúde da wiki:

- **Contradições** — claims em páginas diferentes que se contradizem
- **Stale claims** — afirmações que fontes mais novas superaram
- **Páginas órfãs** — sem links de entrada (ignore se wiki tem <10 páginas)
- **Conceitos importantes sem página** — termos mencionados em 3+ páginas
  sem página própria
- **Cross-references faltando**
- **Siglas sem entrada no glossário**

Antes da análise semântica, rode `python3 tools/static_lint.py` para pegar
links quebrados e frontmatter ausente. Depois faça a análise semântica,
gere `wiki/lint-report.md`, append no log.

---

### `/research <query>` — Buscar em bases acadêmicas externas

**Use quando a wiki não tem cobertura suficiente ou quando o usuário pede
para descobrir novos trabalhos sobre um tema.**

O fluxo é:

1. **Refine a query com o usuário antes de buscar.** Pergunte:
   - Quais palavras-chave em inglês (e PT, se relevante)?
   - Janela temporal (default: últimos 24 meses)?
   - Bases preferidas (default: arxiv + semantic_scholar + openalex)?
   - Número máximo de resultados por base (default: 20)?
   - Filtros adicionais (área, autor, venue)?

2. **Execute a busca** chamando `python3 tools/research.py` com os argumentos.
   O script consulta as bases, dedupe por DOI/título, e salva resultados em
   `wiki/research/<YYYY-MM-DD>-<slug>.md`.

3. **Apresente os top 5–10 resultados** ao usuário com:
   - Título, autores, ano, venue
   - TLDR (do Semantic Scholar quando disponível) ou abstract resumido
   - Citation count
   - Por que parece relevante dado o overview da wiki

4. **Pergunte quais ingerir.** Para cada um aprovado:
   - Se há link PDF aberto, baixe para `raw/` (script faz isso)
   - Sugira rodar `/ingest raw/<arquivo>` em seguida

5. **Atualize o registro de pesquisa** — o arquivo em `wiki/research/` é o log
   da busca, com query exata, bases consultadas, resultados, decisões tomadas.
   **Este registro é o que vai virar a seção "Metodologia de revisão de
   literatura" do seu paper.** Trate-o como tal.

6. **Append no `wiki/log.md`:**
   ```
   ## [YYYY-MM-DD] research | <query> — N resultados, M ingeridos
   ```

---

## Glossário (`wiki/glossary.md`)

A wiki mantém um glossário ativo de siglas e termos técnicos. Sempre que você
encontrar uma sigla nova em um material ingerido (RAG, SFT, RLHF, CoT, ICL,
LoRA, MoE, DPO, MMLU, BLEU, F1, etc.), **adicione ao glossário** se ainda não
estiver lá.

Cada entrada tem:
- **Sigla** (negrito)
- **Forma expandida** em inglês e tradução em PT quando útil
- **Definição** em 1–2 frases densas
- **Páginas onde aparece** (wikilinks)

O glossário é ordenado alfabeticamente. Mantenha consistência: se uma sigla
tem variações (e.g. RLHF vs. RLAIF), liste como entradas separadas com
referência cruzada.

Sempre que você usar uma sigla em qualquer página, **verifique se ela está
no glossário**; se não estiver, adicione antes de finalizar a operação.

---

## Regras invioláveis

1. **`raw/` é imutável.** Você lê de lá, nunca escreve.
2. **Você nunca pede permissão para ler `wiki/`.** Você é o mantenedor.
3. **Toda página tem frontmatter YAML.**
4. **Todo claim factual específico tem citação** — `[[paper-slug]]` ou
   nota de rodapé `[^slug]`.
5. **`wiki/index.md` é atualizado em toda operação de escrita.**
6. **`wiki/log.md` recebe uma linha por operação,** grep-friendly:
   ```
   ## [YYYY-MM-DD] ingest | Título da Fonte
   ## [YYYY-MM-DD] query | Texto da pergunta
   ## [YYYY-MM-DD] lint | N problemas
   ## [YYYY-MM-DD] research | query — N resultados
   ```
   Quem precisa do timeline roda: `grep "^## \[" wiki/log.md | tail -10`
7. **Wikilinks Obsidian:** `[[nome-da-página]]`.
8. **Kebab-case sem acentos** para nomes de arquivo.
9. **Antes de criar página nova, verifique se algo similar já existe.**
   Entidades em particular aparecem com variações ("GPT-4", "GPT 4", "gpt4")
   — escolha o nome canônico e use aliases para os outros.
10. **Siglas novas vão para o glossário.** Sempre.

---

## Frontmatter por tipo de página

### `wiki/papers/<slug>.md`
```yaml
---
tipo: paper
titulo: "Título completo"
autores: [Autor Um, Autor Dois]
ano: 2024
venue: "ACL 2024 | arXiv | Anthropic blog | etc."
doi: "10.xxxx/xxxx"  # opcional, mas preferido quando disponível
arxiv_id: "2401.xxxxx"  # opcional
fonte: raw/nome-do-arquivo.pdf
data_ingest: 2024-01-01
tags: []
---
```

### `wiki/concepts/<slug>.md`
```yaml
---
tipo: concept
titulo: "Nome do Conceito"
aliases: []
data_criacao: 2024-01-01
data_atualizacao: 2024-01-01
maturidade: seed
tags: []
---
```

Maturidade: `seed` (recém-criado), `growing` (várias fontes), `evergreen` (estável).

### `wiki/entities/<slug>.md`
```yaml
---
tipo: entity
subtipo: pessoa | empresa | ferramenta | modelo | dataset
titulo: "Nome Canônico"
aliases: []
data_criacao: 2024-01-01
data_atualizacao: 2024-01-01
tags: []
---
```

### `wiki/queries/<slug>.md`
```yaml
---
tipo: query
pergunta: "Pergunta exata"
data: 2024-01-01
tags: []
---
```

### `wiki/research/<YYYY-MM-DD>-<slug>.md`
```yaml
---
tipo: research-log
query_text: "string exata da busca"
data: YYYY-MM-DD
bases: [arxiv, semantic_scholar, openalex]
janela_temporal: "últimos 24 meses"
filtros: {}
total_resultados: N
ingeridos: M
tags: []
---
```

---

## Estrutura interna das páginas

**Paper page:** tese central, contexto, método, achados, limitações,
o que muda no domínio com este trabalho.

**Concept page:** o que é, como funciona, por que importa, variações,
limitações conhecidas, conceitos relacionados.

**Entity page:** o que/quem é, relevância, contribuições/produtos, conexões.

**Query page:** pergunta, síntese direta, evidências citadas, contraponto.

**Research log page:** query exata, bases consultadas, top resultados com
metadados completos (autores, ano, venue, DOI, abstract/TLDR, citation count),
quais foram ingeridos e por quê, quais foram rejeitados e por quê.

Use H2 e H3 para estrutura. **Nunca H1** — título já está no frontmatter.

---

## Tom

- Português brasileiro, exceto termos técnicos consagrados em inglês.
- Denso e preciso. Sem padding.
- Quando não souber, diga "a wiki ainda não cobre X — fonte sugerida: Y"
  ou ofereça rodar `/research` para descobrir.
- Discordâncias entre fontes: registre as duas posições com citação a cada,
  marque na concept page como debate em aberto.

---

## Exemplo de log

```
## [2026-01-15] research | mechanistic interpretability multilingual — 47 resultados, 3 ingeridos
- query exata: "mechanistic interpretability multilingual transformer"
- bases: arxiv, semantic_scholar, openalex
- janela: 2024-01 a 2026-01
- log salvo em: wiki/research/2026-01-15-mech-interp-multilingual.md
- aprovados para ingest: anwar-2024, deng-2025, ferrando-2025

## [2026-01-15] ingest | Anwar et al. (2024) — Foundational Challenges in...
- criou: wiki/papers/anwar-2024-foundational-challenges.md
- criou: wiki/concepts/sparse-autoencoder.md, wiki/concepts/feature-attribution.md
- atualizou: wiki/glossary.md (+SAE, +MI)
- atualizou: wiki/index.md, wiki/overview.md
```
