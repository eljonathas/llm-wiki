# Bases Acadêmicas Consultadas

> Documentação das bases que o comando `/research` consulta.
> Esta página vira referência para a seção de **Metodologia** do seu paper.

---

## Por que essas bases

Todas escolhidas por:
1. **Acesso aberto e gratuito** — sem chave de API, sem paywall
2. **Cobertura ampla** — combinadas indexam >250M de trabalhos
3. **Aceitação acadêmica** — referenciadas em literature reviews publicadas
4. **APIs estáveis** — documentadas, com termos de uso claros
5. **Metadados ricos** — DOI, abstract, citation count, open access PDF

## As três bases

### arXiv

- **URL da API:** `https://export.arxiv.org/api/query`
- **Cobertura:** preprints em CS, Math, Physics, Stats, Bio, Econ
- **Particularmente forte em:** ML/NLP/AI (cs.CL, cs.LG), Math, Física teórica
- **Não tem:** peer-review (são preprints), citações
- **Documentação:** https://info.arxiv.org/help/api/index.html
- **Limites:** ~1 req/segundo recomendado

**Quando confiar mais nesta base:** trabalhos de fronteira (últimos 6 meses)
em ML/NLP, antes de irem para conferências.

### Semantic Scholar (Allen AI)

- **URL da API:** `https://api.semanticscholar.org/graph/v1/`
- **Cobertura:** ~200M de papers, todas as áreas
- **Particularmente forte em:** CS, biomedicina; grafo de citações; **TLDR
  gerado por IA** para cada paper
- **Documentação:** https://api.semanticscholar.org/api-docs/graph
- **Limites:** 100 req / 5min (sem chave), 1000 req/sec (com chave gratuita)

**Quando confiar mais nesta base:** quando você quer **TLDR auto-gerada** e
**influential citations** (citações de alto impacto, não só contagem bruta).

### OpenAlex

- **URL da API:** `https://api.openalex.org/`
- **Cobertura:** 250M+ trabalhos, todas as áreas, sucessor do Microsoft Academic Graph
- **Particularmente forte em:** metadados estruturados, instituições, conceitos
  (taxonomia automática), abstract via inverted index, citation network
- **Documentação:** https://docs.openalex.org/
- **Limites:** 100k req/dia (pool aberto), maior com `mailto` (polite pool)

**Quando confiar mais nesta base:** análises bibliométricas, mapeamento por
instituição/autor, citation network estruturado.

---

## Combinação e dedupe

O script `tools/research.py` consulta as três em sequência e deduplica por:

1. **DOI** (preferido — identificador universal)
2. **arXiv ID** (quando DOI ausente)
3. **Título normalizado** (fallback — case-insensitive, sem pontuação)

Quando o mesmo paper aparece em N bases, os metadados são **consolidados**:
o DOI vem de uma base, o TLDR de outra, o PDF aberto de uma terceira.
O campo `sources` registra de onde cada paper veio.

## Ranqueamento

O ranqueamento é **deliberadamente transparente** e não usa ML/embeddings.
A ordenação é por tupla decrescente:

```
(número de bases que indexam, citation count, ano)
```

**Justificativa:**
- **Múltiplas bases** = mais provável de ser trabalho consolidado, não obscuro
- **Citações** = sinal de impacto (com ressalvas para trabalhos muito recentes)
- **Ano** = empate decidido pelo mais recente

Para trabalhos recentes (sem tempo para acumular citações), o ranqueamento
favorece presença em múltiplas bases.

---

## Bases NÃO usadas (e por quê)

| Base | Por que não usar por padrão |
|------|------------------------------|
| Google Scholar | Sem API oficial, scraping fere ToS |
| Web of Science | Pago, requer institucional |
| Scopus | Pago, requer institucional |
| Crossref | Bom para DOI lookup, mas busca textual pior que as outras 3 |
| PubMed | Excelente para biomedicina; adicionar se foco for saúde |
| CORE | Cobertura sobreposta com OpenAlex; latência maior |

Se sua área é biomedicina/saúde, considere adicionar PubMed via E-utilities
(`https://eutils.ncbi.nlm.nih.gov/entrez/eutils/`) no `research.py`.

---

## Como citar esta metodologia em um paper

Sugestão de texto para a seção de Metodologia:

> Conduzimos a revisão de literatura entre [DATA INICIAL] e [DATA FINAL],
> consultando programaticamente três bases acadêmicas abertas: arXiv,
> Semantic Scholar e OpenAlex. As buscas foram executadas com a string
> `"<query>"`, filtradas para publicações a partir de [YYYY-MM]. Os resultados
> foram deduplicados por DOI (com fallback para arXiv ID e título normalizado)
> e ranqueados pelo número de bases indexadoras, contagem de citações e ano.
> De [N] resultados únicos, [M] foram selecionados para análise completa após
> revisão de título, abstract e TLDR. Os critérios de inclusão foram: [...].
> Os critérios de exclusão foram: [...]. O log auditável de cada busca está
> disponível em [link para wiki/research/ ou supplementary material].

Você pode anexar os arquivos de `wiki/research/` como **supplementary material**
do paper — eles têm a query exata, o timestamp, e a decisão de inclusão/exclusão
de cada paper retornado. Isso atende ao critério PRISMA de reprodutibilidade.

---

## Configuração de User-Agent

Por boas práticas (e exigência da OpenAlex para entrar no "polite pool"),
configure seu email no `.claude/settings.json`:

```json
{
  "env": {
    "WIKI_USER_AGENT": "llm-wiki-research/1.0 (mailto:seu-email@dominio.edu)"
  }
}
```

Você identifica o tráfego como pesquisa acadêmica, e as APIs te dão prioridade.
