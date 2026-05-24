# Log

> Histórico cronológico, append-only. Formato grep-friendly:
>
>     grep "^## \[" log.md | tail -10
>
> Padrão de cada entrada:
>
>     ## [YYYY-MM-DD] <op> | <descrição curta>
>     - bullets opcionais com arquivos tocados, fontes consultadas, etc.
>
> Onde `<op>` é uma de:
> - `ingest` — uma nova fonte foi processada
> - `query` — uma pergunta foi respondida (e talvez arquivada)
> - `lint` — auditoria executada
> - `research` — busca em bases acadêmicas externas

---
