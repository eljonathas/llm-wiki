#!/usr/bin/env python3
"""
research.py — Busca papers em bases acadêmicas e registra resultados auditáveis.

Bases consultadas (todas gratuitas, sem API key):
- arXiv API           (https://info.arxiv.org/help/api/index.html)
- Semantic Scholar    (https://api.semanticscholar.org/api-docs/graph)
- OpenAlex            (https://docs.openalex.org/)

Uso:
    python3 tools/research.py --query "mechanistic interpretability transformer" \\
                              --bases arxiv,semantic_scholar,openalex \\
                              --desde 2024-01 \\
                              --limite 20 \\
                              --output wiki/research/2026-05-24-mech-interp.md

O output é um markdown auditável com:
- frontmatter YAML (query exata, bases, datas, filtros)
- tabela de resultados deduplicados, ordenados por relevância × citações
- abstract/TLDR de cada resultado
- metadados completos (DOI, arXiv ID, OpenAlex ID, PDF url quando aberto)

Este arquivo é a base da seção de "Metodologia de Revisão de Literatura"
de um paper acadêmico. Trate-o como evidência primária.
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


USER_AGENT = os.environ.get(
    "WIKI_USER_AGENT",
    "llm-wiki-research/1.0 (mailto:set-your-email@example.com)",
)

ARXIV_BASE = "https://export.arxiv.org/api/query"
S2_BASE = "https://api.semanticscholar.org/graph/v1/paper/search"
OPENALEX_BASE = "https://api.openalex.org/works"

ATOM_NS = "{http://www.w3.org/2005/Atom}"
ARXIV_NS = "{http://arxiv.org/schemas/atom}"


# ----------------------------------------------------------------------
# HTTP helpers
# ----------------------------------------------------------------------

def http_get(url: str, headers: dict | None = None, retries: int = 3) -> bytes:
    """GET com retries simples e UA respeitoso."""
    hdrs = {"User-Agent": USER_AGENT}
    if headers:
        hdrs.update(headers)
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read()
        except Exception as e:  # noqa: BLE001
            last_err = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Falha ao buscar {url}: {last_err}")


# ----------------------------------------------------------------------
# arXiv
# ----------------------------------------------------------------------

def search_arxiv(query: str, limit: int, since: str | None) -> list[dict[str, Any]]:
    """
    arXiv API.

    Doc: https://info.arxiv.org/help/api/user-manual.html
    Não tem filtro de data nativo robusto na query; filtramos pós-busca.
    """
    params = {
        "search_query": f"all:{query}",
        "start": "0",
        "max_results": str(min(limit, 50)),
        "sortBy": "relevance",
        "sortOrder": "descending",
    }
    url = ARXIV_BASE + "?" + urllib.parse.urlencode(params)
    xml_data = http_get(url)
    root = ET.fromstring(xml_data)

    results = []
    for entry in root.findall(f"{ATOM_NS}entry"):
        arxiv_id_full = (entry.findtext(f"{ATOM_NS}id") or "").strip()
        arxiv_id = arxiv_id_full.rsplit("/", 1)[-1]
        # Remove versão (v1, v2, ...) para canônico
        arxiv_id_canon = re.sub(r"v\d+$", "", arxiv_id)

        published = (entry.findtext(f"{ATOM_NS}published") or "").strip()
        title = (entry.findtext(f"{ATOM_NS}title") or "").strip().replace("\n", " ")
        summary = (entry.findtext(f"{ATOM_NS}summary") or "").strip().replace("\n", " ")

        authors = []
        for a in entry.findall(f"{ATOM_NS}author"):
            name = a.findtext(f"{ATOM_NS}name")
            if name:
                authors.append(name.strip())

        pdf_url = None
        for link in entry.findall(f"{ATOM_NS}link"):
            if link.attrib.get("title") == "pdf":
                pdf_url = link.attrib.get("href")

        # Categoria primária
        primary_cat = entry.find(f"{ARXIV_NS}primary_category")
        category = primary_cat.attrib.get("term") if primary_cat is not None else None

        # Filtro de data
        if since:
            pub_year_month = published[:7]  # YYYY-MM
            if pub_year_month < since:
                continue

        results.append({
            "source": "arxiv",
            "arxiv_id": arxiv_id_canon,
            "title": title,
            "authors": authors,
            "year": int(published[:4]) if published[:4].isdigit() else None,
            "published": published[:10],
            "venue": "arXiv",
            "category": category,
            "abstract": summary,
            "tldr": None,
            "citation_count": None,
            "doi": None,
            "openalex_id": None,
            "open_access_pdf_url": pdf_url,
            "url": f"https://arxiv.org/abs/{arxiv_id_canon}",
        })

    return results


# ----------------------------------------------------------------------
# Semantic Scholar
# ----------------------------------------------------------------------

def search_semantic_scholar(query: str, limit: int, since: str | None) -> list[dict[str, Any]]:
    """
    Semantic Scholar Graph API — paper/search.

    Doc: https://api.semanticscholar.org/api-docs/graph
    Sem chave: rate limit ~100 req / 5min. Pedimos só campos necessários.
    """
    fields = (
        "title,authors,year,venue,abstract,tldr,citationCount,"
        "externalIds,openAccessPdf,publicationDate"
    )
    params = {
        "query": query,
        "limit": str(min(limit, 100)),
        "fields": fields,
    }
    url = S2_BASE + "?" + urllib.parse.urlencode(params)
    try:
        data = json.loads(http_get(url))
    except Exception as e:  # noqa: BLE001
        print(f"  [aviso] Semantic Scholar falhou: {e}", file=sys.stderr)
        return []

    results = []
    for item in data.get("data", []):
        year = item.get("year")
        pub_date = item.get("publicationDate") or ""
        if since and pub_date:
            if pub_date[:7] < since:
                continue
        elif since and year:
            if f"{year}-12" < since:
                continue

        external_ids = item.get("externalIds") or {}
        doi = external_ids.get("DOI")
        arxiv_id = external_ids.get("ArXiv")

        open_access = item.get("openAccessPdf") or {}
        pdf_url = open_access.get("url")

        tldr_obj = item.get("tldr") or {}
        tldr = tldr_obj.get("text") if tldr_obj else None

        authors = [a.get("name") for a in (item.get("authors") or []) if a.get("name")]

        results.append({
            "source": "semantic_scholar",
            "arxiv_id": arxiv_id,
            "title": item.get("title") or "",
            "authors": authors,
            "year": year,
            "published": pub_date or (f"{year}-01-01" if year else None),
            "venue": item.get("venue") or None,
            "category": None,
            "abstract": item.get("abstract") or "",
            "tldr": tldr,
            "citation_count": item.get("citationCount"),
            "doi": doi,
            "openalex_id": None,
            "open_access_pdf_url": pdf_url,
            "url": f"https://www.semanticscholar.org/paper/{item.get('paperId')}" if item.get("paperId") else None,
        })

    return results


# ----------------------------------------------------------------------
# OpenAlex
# ----------------------------------------------------------------------

def search_openalex(query: str, limit: int, since: str | None) -> list[dict[str, Any]]:
    """
    OpenAlex API — works.

    Doc: https://docs.openalex.org/api-entities/works/search-works
    Sem chave; pedimos para identificar via `mailto` (polite pool).
    """
    filters = []
    if since:
        # since vem como YYYY-MM; OpenAlex aceita from_publication_date=YYYY-MM-DD
        filters.append(f"from_publication_date:{since}-01")

    params = {
        "search": query,
        "per_page": str(min(limit, 50)),
        "sort": "relevance_score:desc",
    }
    if filters:
        params["filter"] = ",".join(filters)

    email_match = re.search(r"mailto:([^)\s]+)", USER_AGENT)
    if email_match:
        params["mailto"] = email_match.group(1)

    url = OPENALEX_BASE + "?" + urllib.parse.urlencode(params)
    try:
        data = json.loads(http_get(url))
    except Exception as e:  # noqa: BLE001
        print(f"  [aviso] OpenAlex falhou: {e}", file=sys.stderr)
        return []

    results = []
    for item in data.get("results", []):
        doi = item.get("doi")
        if doi and doi.startswith("https://doi.org/"):
            doi = doi.replace("https://doi.org/", "")

        # arXiv ID via locations
        arxiv_id = None
        for loc in item.get("locations") or []:
            src = (loc.get("source") or {}).get("display_name") or ""
            if "arxiv" in src.lower():
                landing = loc.get("landing_page_url") or ""
                m = re.search(r"arxiv\.org/abs/([\d.]+)", landing)
                if m:
                    arxiv_id = m.group(1)
                    break

        # PDF aberto
        oa = item.get("open_access") or {}
        pdf_url = oa.get("oa_url")

        authors = []
        for auth in item.get("authorships") or []:
            name = (auth.get("author") or {}).get("display_name")
            if name:
                authors.append(name)

        venue = None
        primary_loc = item.get("primary_location") or {}
        if primary_loc:
            src = primary_loc.get("source") or {}
            venue = src.get("display_name")

        # Abstract vem invertido em OpenAlex; reconstruir
        abstract = reconstruct_openalex_abstract(item.get("abstract_inverted_index"))

        results.append({
            "source": "openalex",
            "arxiv_id": arxiv_id,
            "title": item.get("title") or "",
            "authors": authors,
            "year": item.get("publication_year"),
            "published": item.get("publication_date"),
            "venue": venue,
            "category": None,
            "abstract": abstract,
            "tldr": None,
            "citation_count": item.get("cited_by_count"),
            "doi": doi,
            "openalex_id": item.get("id"),
            "open_access_pdf_url": pdf_url,
            "url": item.get("id"),
        })

    return results


def reconstruct_openalex_abstract(inverted: dict[str, list[int]] | None) -> str:
    """OpenAlex retorna abstract como inverted index; reconstrói o texto."""
    if not inverted:
        return ""
    positions: dict[int, str] = {}
    for word, idxs in inverted.items():
        for i in idxs:
            positions[i] = word
    if not positions:
        return ""
    return " ".join(positions[i] for i in sorted(positions))


# ----------------------------------------------------------------------
# Dedup e ranking
# ----------------------------------------------------------------------

def normalize_title(title: str) -> str:
    title = title.lower()
    title = re.sub(r"[^\w\s]", "", title)
    title = re.sub(r"\s+", " ", title).strip()
    return title


def dedupe(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Dedupe por chave (doi → arxiv_id → título_normalizado),
    consolidando metadados de fontes diferentes para o mesmo paper.
    """
    by_key: dict[str, dict[str, Any]] = {}
    for r in results:
        key = None
        if r.get("doi"):
            key = f"doi:{r['doi'].lower()}"
        elif r.get("arxiv_id"):
            key = f"arxiv:{r['arxiv_id']}"
        else:
            t = normalize_title(r.get("title", ""))
            if t:
                key = f"title:{t}"
        if not key:
            continue

        if key not in by_key:
            r["sources"] = [r["source"]]
            by_key[key] = r
        else:
            existing = by_key[key]
            existing["sources"].append(r["source"])
            # Consolida campos faltantes do registro existente
            for field in ["doi", "arxiv_id", "openalex_id", "tldr",
                          "citation_count", "venue", "open_access_pdf_url",
                          "abstract"]:
                if not existing.get(field) and r.get(field):
                    existing[field] = r[field]
    return list(by_key.values())


def rank(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Ranqueia por: presença em múltiplas bases → citações → ano (mais recente).
    Score simples; deliberadamente transparente.
    """
    def score(r: dict[str, Any]) -> tuple:
        n_sources = len(r.get("sources") or [r.get("source")])
        cites = r.get("citation_count") or 0
        year = r.get("year") or 0
        return (n_sources, cites, year)
    return sorted(results, key=score, reverse=True)


# ----------------------------------------------------------------------
# Output
# ----------------------------------------------------------------------

def slugify(text: str, max_len: int = 50) -> str:
    text = text.lower()
    text = re.sub(r"[àáâãäå]", "a", text)
    text = re.sub(r"[èéêë]", "e", text)
    text = re.sub(r"[ìíîï]", "i", text)
    text = re.sub(r"[òóôõö]", "o", text)
    text = re.sub(r"[ùúûü]", "u", text)
    text = re.sub(r"[ç]", "c", text)
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    text = re.sub(r"\s+", "-", text.strip())
    return text[:max_len].rstrip("-")


def write_research_log(
    out_path: Path,
    query: str,
    bases: list[str],
    since: str | None,
    limit: int,
    results: list[dict[str, Any]],
) -> None:
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    today = datetime.now().strftime("%Y-%m-%d")

    yaml = [
        "---",
        "tipo: research-log",
        f'query_text: "{query}"',
        f"data: {today}",
        f"executado_em: {timestamp}",
        f"bases: [{', '.join(bases)}]",
        f"janela_temporal: \"desde {since or 'sem filtro'}\"",
        f"limite_por_base: {limit}",
        f"total_resultados_unicos: {len(results)}",
        "ingeridos: 0",
        "tags: []",
        "---",
        "",
    ]

    md = [
        f"# Research Log — {today}",
        "",
        "## Query e parâmetros",
        "",
        f"- **Query exata:** `{query}`",
        f"- **Bases consultadas:** {', '.join(bases)}",
        f"- **Janela:** desde {since or 'sem filtro'}",
        f"- **Limite por base:** {limit}",
        f"- **Executado em:** {timestamp}",
        f"- **User-Agent:** `{USER_AGENT}`",
        "",
        f"## Resultados ({len(results)} únicos após dedupe)",
        "",
        "Ranqueados por: nº de bases que indexam → citações → ano.",
        "",
    ]

    for i, r in enumerate(results, start=1):
        authors = ", ".join(r.get("authors") or []) or "—"
        year = r.get("year") or "—"
        venue = r.get("venue") or "—"
        cites = r.get("citation_count")
        cites_str = f"{cites}" if cites is not None else "—"
        sources = ", ".join(r.get("sources") or [])

        md.append(f"### {i}. {r.get('title') or '(sem título)'}")
        md.append("")
        md.append(f"- **Autores:** {authors}")
        md.append(f"- **Ano:** {year}  | **Venue:** {venue}  | **Citações:** {cites_str}")
        md.append(f"- **Indexado em:** {sources}")

        if r.get("doi"):
            md.append(f"- **DOI:** [{r['doi']}](https://doi.org/{r['doi']})")
        if r.get("arxiv_id"):
            md.append(f"- **arXiv:** [{r['arxiv_id']}](https://arxiv.org/abs/{r['arxiv_id']})")
        if r.get("openalex_id"):
            md.append(f"- **OpenAlex:** {r['openalex_id']}")
        if r.get("open_access_pdf_url"):
            md.append(f"- **PDF aberto:** {r['open_access_pdf_url']}")
        if r.get("category"):
            md.append(f"- **Categoria arXiv:** `{r['category']}`")

        if r.get("tldr"):
            md.append("")
            md.append(f"**TLDR (Semantic Scholar):** {r['tldr']}")

        if r.get("abstract"):
            md.append("")
            md.append("**Abstract:**")
            md.append("")
            abs_text = r["abstract"][:1500]
            if len(r["abstract"]) > 1500:
                abs_text += "…"
            md.append(f"> {abs_text}")

        md.append("")
        md.append("---")
        md.append("")

    # Seção de curadoria (preenchida pelo Claude depois)
    md.append("## Curadoria")
    md.append("")
    md.append("> Esta seção é preenchida pelo Claude/usuário durante o `/research`.")
    md.append("> Mantém a auditabilidade da decisão de inclusão/exclusão para o paper.")
    md.append("")
    md.append("**Aprovados para ingest:** (preencher)")
    md.append("")
    md.append("**Rejeitados com motivo:** (preencher)")
    md.append("")
    md.append("**Ainda em avaliação:** (preencher)")
    md.append("")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(yaml + md), encoding="utf-8")


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="Busca papers em bases acadêmicas")
    parser.add_argument("--query", required=True, help="String de busca")
    parser.add_argument(
        "--bases",
        default="arxiv,semantic_scholar,openalex",
        help="Bases separadas por vírgula",
    )
    parser.add_argument(
        "--desde",
        default=None,
        help="Data mínima de publicação YYYY-MM (default: sem filtro)",
    )
    parser.add_argument(
        "--limite",
        type=int,
        default=20,
        help="Limite por base (default: 20)",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Caminho do markdown de saída (default: wiki/research/<data>-<slug>.md)",
    )
    args = parser.parse_args()

    bases = [b.strip() for b in args.bases.split(",") if b.strip()]
    valid = {"arxiv", "semantic_scholar", "openalex"}
    invalid = [b for b in bases if b not in valid]
    if invalid:
        print(f"Bases inválidas: {invalid}. Válidas: {valid}", file=sys.stderr)
        return 1

    if args.output:
        out_path = Path(args.output)
    else:
        today = datetime.now().strftime("%Y-%m-%d")
        slug = slugify(args.query)
        out_path = Path(f"wiki/research/{today}-{slug}.md")

    print(f"🔍 Query: {args.query}")
    print(f"   Bases: {', '.join(bases)}")
    print(f"   Desde: {args.desde or '(sem filtro)'}")
    print(f"   Limite/base: {args.limite}")
    print("")

    all_results: list[dict[str, Any]] = []

    errors: list[str] = []

    def try_base(name: str, fn) -> None:
        print(f"  → {name}...")
        try:
            r = fn(args.query, args.limite, args.desde)
            print(f"     {len(r)} resultados")
            all_results.extend(r)
        except Exception as e:  # noqa: BLE001
            msg = f"{name} falhou: {e}"
            print(f"     [erro] {msg}", file=sys.stderr)
            errors.append(msg)

    if "arxiv" in bases:
        try_base("arXiv", search_arxiv)
        time.sleep(1)  # polite

    if "semantic_scholar" in bases:
        try_base("Semantic Scholar", search_semantic_scholar)
        time.sleep(1)

    if "openalex" in bases:
        try_base("OpenAlex", search_openalex)

    if not all_results and errors:
        print("\n❌ Nenhuma base retornou resultados. Erros:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 2

    print(f"\n  Total bruto: {len(all_results)}")
    deduped = dedupe(all_results)
    ranked = rank(deduped)
    print(f"  Após dedupe: {len(ranked)}")

    write_research_log(
        out_path,
        query=args.query,
        bases=bases,
        since=args.desde,
        limit=args.limite,
        results=ranked,
    )

    print(f"\n✓ Log salvo em: {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
