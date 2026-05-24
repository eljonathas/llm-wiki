#!/usr/bin/env python3
"""
static_lint.py — Checagens estáticas rápidas da wiki, sem LLM.

Pega o que não vale gastar tokens de LLM para verificar:
- wikilinks [[X]] que apontam para arquivos inexistentes
- frontmatter YAML ausente ou malformado
- páginas com menos de 200 chars de conteúdo
- siglas (>=2 letras maiúsculas em sequência) usadas em páginas mas ausentes
  do wiki/glossary.md

Uso (a partir da raiz do projeto):
    python3 tools/static_lint.py

A análise semântica (contradições, gaps, órfãos contextuais) é feita pelo
Claude via /lint — esses casos exigem leitura real do conteúdo.
"""

import re
import sys
from pathlib import Path


WIKI_FOLDERS = [
    "wiki/papers",
    "wiki/concepts",
    "wiki/entities",
    "wiki/queries",
    "wiki/research",
]

# Siglas que são parte do PT/EN comum e não vale a pena alertar
SIGLAS_IGNORADAS = {
    "PT", "EN", "BR", "US", "UK", "USA", "AI", "IA", "PDF", "HTML", "CSS",
    "JS", "JSON", "YAML", "URL", "URI", "API", "CLI", "GUI", "OS", "TLDR",
    "FAQ", "ID", "IDE", "IO", "DOI", "ISBN", "I", "II", "III", "IV", "V",
    "VI", "VII", "VIII", "IX", "X", "TV", "DVD", "CD", "OK",
}


def find_wikilinks(content: str) -> list[str]:
    return re.findall(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]", content)


def slug_to_paths(link: str) -> list[Path]:
    slug = link.strip().lower().replace(" ", "-")
    paths = []
    for folder in WIKI_FOLDERS:
        paths.append(Path(folder) / f"{slug}.md")
    paths.append(Path("wiki") / f"{slug}.md")
    return paths


def has_frontmatter(content: str) -> bool:
    if not content.startswith("---"):
        return False
    end = content.find("---", 3)
    return end != -1


def body_length(content: str) -> int:
    body = re.sub(r"^---.*?---\s*", "", content, count=1, flags=re.DOTALL)
    return len(body.strip())


def extract_acronyms(content: str) -> set[str]:
    """Encontra siglas em CAIXA ALTA com 2+ letras. Heurística simples."""
    # Remove frontmatter para não pegar siglas em tags YAML
    body = re.sub(r"^---.*?---\s*", "", content, count=1, flags=re.DOTALL)
    # Remove code blocks (não queremos linter alertar sobre código)
    body = re.sub(r"```.*?```", "", body, flags=re.DOTALL)
    body = re.sub(r"`[^`]+`", "", body)
    # Remove URLs
    body = re.sub(r"https?://\S+", "", body)
    # Remove wikilinks (não devem contar como siglas, mesmo se tiverem maiúsculas)
    body = re.sub(r"\[\[[^\]]+\]\]", "", body)

    # Sigla: 2+ letras maiúsculas, opcionalmente seguidas de números ou hífen
    # Ex: RAG, LLM, GPT-4, RLHF, BERT, T5
    pattern = r"\b([A-Z]{2,}[A-Z0-9-]*)\b"
    matches = set(re.findall(pattern, body))

    return matches - SIGLAS_IGNORADAS


def get_defined_acronyms(glossary_path: Path) -> set[str]:
    """Lê wiki/glossary.md e extrai siglas definidas."""
    if not glossary_path.exists():
        return set()
    content = glossary_path.read_text(encoding="utf-8")
    # Procura por padrões "**SIGLA**" no início de linhas/parágrafos
    # ou linhas começando com "## SIGLA"
    bolded = set(re.findall(r"\*\*([A-Z][A-Z0-9-]+)\*\*", content))
    headers = set(re.findall(r"^##+\s+([A-Z][A-Z0-9-]+)", content, re.MULTILINE))
    return bolded | headers


def main() -> int:
    pages: list[Path] = []
    for folder in WIKI_FOLDERS:
        p = Path(folder)
        if p.exists():
            pages.extend(sorted(p.glob("*.md")))

    if not pages:
        print("Wiki ainda vazia — nada a verificar estaticamente.")
        return 0

    broken_links: list[str] = []
    missing_frontmatter: list[str] = []
    empty_pages: list[str] = []
    undefined_acronyms: dict[str, list[str]] = {}  # sigla -> [páginas onde aparece]

    defined = get_defined_acronyms(Path("wiki/glossary.md"))

    for page in pages:
        content = page.read_text(encoding="utf-8")

        if not has_frontmatter(content):
            missing_frontmatter.append(str(page))

        if body_length(content) < 200:
            empty_pages.append(str(page))

        for link in find_wikilinks(content):
            if not any(p.exists() for p in slug_to_paths(link)):
                broken_links.append(f"{page} → [[{link}]]")

        for sigla in extract_acronyms(content):
            if sigla not in defined:
                undefined_acronyms.setdefault(sigla, []).append(str(page))

    print(f"Páginas analisadas: {len(pages)}")
    print(f"Siglas no glossário: {len(defined)}")
    print()

    print(f"⚠ Links quebrados: {len(broken_links)}")
    for line in broken_links:
        print(f"  - {line}")

    print(f"\n⚠ Frontmatter ausente: {len(missing_frontmatter)}")
    for line in missing_frontmatter:
        print(f"  - {line}")

    print(f"\n⚠ Páginas com pouco conteúdo (<200 chars): {len(empty_pages)}")
    for line in empty_pages:
        print(f"  - {line}")

    print(f"\n⚠ Siglas usadas mas não definidas em glossary.md: {len(undefined_acronyms)}")
    # Ordena por frequência decrescente
    for sigla, where in sorted(
        undefined_acronyms.items(),
        key=lambda kv: (-len(kv[1]), kv[0]),
    ):
        n = len(where)
        sample = where[0] if n == 1 else f"{where[0]} (e +{n-1} outras)"
        print(f"  - {sigla} → {sample}")

    total = (
        len(broken_links)
        + len(missing_frontmatter)
        + len(empty_pages)
        + len(undefined_acronyms)
    )
    print(f"\nTotal de problemas estáticos: {total}")

    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
