---
name: base-casos
description: >
  Consultar e alimentar a base de casos da SS Assessoria Contábil — todos os clientes e
  processos, pesquisáveis por número de processo, CPF/CNPJ, nome da parte, cliente, data do
  trabalho, escritório, status ou texto livre, com linha do tempo por caso. Use esta skill
  sempre que o pedido envolver "buscar caso", "consultar cliente", "qual o status do processo",
  "quais casos temos de [cliente]", "casos do CPF", "trabalhos de [período]", "linha do tempo
  do caso", "histórico do cliente", "registrar caso na base", "quantos casos", ou qualquer
  consulta ao acervo de processos da SS. Também acione para exportar a base em planilha e
  para a carga inicial dos clientes existentes.
---

# Base de casos — SS Assessoria Contábil

Banco único (SQLite) com todos os casos da SS: processo, partes com CPF/CNPJ, trabalhos
entregues e linha do tempo. Consulta por qualquer combinação de filtros, exporta em XLSX/CSV.

A ferramenta é `scripts/ss_base.py` — só biblioteca padrão do Python, não exige instalação.
O esquema completo das tabelas está em `references/schema.md`.

---

## Onde o banco vive

Nesta ordem de precedência:

1. `--db CAMINHO`
2. variável de ambiente `SS_BASE_DB`
3. `$SS_BASE_DIR/base_casos.db`
4. `~/SS_BASE/base_casos.db` (padrão)

O banco contém CPF e dados de clientes: **nunca** o versione em git nem o publique. O arquivo
canônico vive no OneDrive da SS:

```
COMPARTILHADA TRABALHOS/BASE DE CASOS/base_casos.db
COMPARTILHADA TRABALHOS/BASE DE CASOS/BASE_CASOS_SS.xlsx
```

Rotina de uma sessão de trabalho:

1. Baixar o `base_casos.db` do OneDrive para a cópia local (`read_resource` → salvar).
2. Consultar e gravar localmente.
3. Ao terminar, subir o arquivo de volta (`sharepoint_update_file`) e regerar o
   `BASE_CASOS_SS.xlsx`.

Se a sessão for só de consulta, não precisa subir nada.

---

## Consultas

```bash
B="python3 scripts/ss_base.py"

# por número de processo (qualquer formato — com ou sem pontuação, parcial)
$B buscar --processo 6000679-12.2026.4.06.3805
$B buscar --processo 6000679

# por CPF ou CNPJ (com ou sem pontuação)
$B buscar --cpf 123.456.789-00

# por nome da parte ou do cliente
$B buscar --nome "monte alegre"

# por data do trabalho (aceita DD/MM/AAAA, DD.MM.AA, AAAA-MM-DD)
$B buscar --de 01/01/2026 --ate 31/03/2026

# filtro geral, em texto livre — varre cliente, partes, natureza, foro,
# títulos de trabalhos e descrições de eventos
$B buscar --texto "prorrogação rural"

# combinações
$B buscar --escritorio ajure --status ativo --tipo parecer --de 01/01/2025

# saída em JSON para encadear com outro processamento
$B buscar --nome vanduir --json
```

Dossiê completo de um caso, com linha do tempo consolidada (trabalhos + eventos em ordem
cronológica):

```bash
$B ver 6000679-12.2026.4.06.3805      # aceita nº de processo, id ou nome do cliente
$B ver "monte alegre" --json
```

Panorama do acervo:

```bash
$B stats
```

---

## Alimentação

```bash
# caso (cria ou atualiza — casa pelo número do processo)
$B caso add --processo "6000679-12.2026.4.06.3805" \
  --cliente "COMPANHIA AGROPECUÁRIA MONTE ALEGRE" \
  --natureza "Liquidação de sentença por arbitramento" \
  --foro "Vara Única Cível de São Sebastião do Paraíso (MG)" \
  --npj "..." --agencia "..." --escritorio "AJURE" --advogado "..." \
  --perito "Welber Fernandes Silva" --valor-causa "R$ 54.036.307,55" \
  --status ativo --pasta-url "https://silvioabdala-my.sharepoint.com/..."

# partes
$B parte add --processo "6000679-12.2026.4.06.3805" \
  --nome "Companhia Agropecuária Monte Alegre" --cpf "00.000.000/0001-00" --papel autor

# trabalho entregue
$B trabalho add --processo "6000679-12.2026.4.06.3805" \
  --data 02/09/2026 --tipo quesitos --titulo "Quesitos — evento 28" \
  --arquivo "QUESITOS - MONTE ALEGRE.docx" --url "https://..." \
  --nf 1234 --valor "R$ 4.500,00" --pago não

# evento processual (linha do tempo)
$B evento add --processo "6000679-12.2026.4.06.3805" \
  --data 04/09/2026 --tipo prazo \
  --descricao "Prazo do evento 37 para quesitos e assistente técnico"
```

Valores em R$ e datas em qualquer formato brasileiro são normalizados automaticamente.
Números de processo são normalizados para CNJ quando têm 20 dígitos, e a busca funciona
com ou sem pontuação.

`status` sugeridos: `ativo`, `sentenciado`, `acordo`, `recurso`, `arquivado`, `suspenso`.

`tipo` de trabalho sugeridos: `parecer`, `quesitos`, `calculos`, `impugnacao`,
`documento elucidativo`, `assistencia tecnica`, `relato do caso`, `atualizacao`.

---

## Carga em lote

Para importar vários casos de uma vez, monte um JSON (lista de casos, com partes, trabalhos
e eventos aninhados) e importe:

```bash
$B importar casos.json
```

```json
[
  {
    "numero_processo": "6000679-12.2026.4.06.3805",
    "cliente": "COMPANHIA AGROPECUÁRIA MONTE ALEGRE",
    "natureza": "Liquidação por arbitramento",
    "pasta_url": "https://...",
    "partes":    [{ "nome": "...", "cpf_cnpj": "...", "papel": "autor" }],
    "trabalhos": [{ "data": "01/09/2026", "tipo": "quesitos", "titulo": "...", "url": "..." }],
    "eventos":   [{ "data": "04/09/2026", "tipo": "prazo", "descricao": "..." }]
  }
]
```

A importação é idempotente por número de processo: rodar duas vezes atualiza o caso em vez de
duplicá-lo. Trabalhos e eventos, porém, são sempre acrescentados — não reimporte o mesmo lote.

### Carga inicial dos clientes existentes

Feita uma vez, em duas frentes:

**Frente 1 — pastas do OneDrive (casos ativos).** Percorra
`Trabalhos em Andamento-Processos` com `sharepoint_folder_search` paginado
(`nextOffset` de 50 em 50), filtrando pelo `webUrl` para pegar só o nível de cliente. Para
cada pasta: nome do cliente, `webUrl`, `itemId` e, quando houver `RELATO DO CASO.docx`,
leia-o para extrair processo, natureza, foro e partes. Monte o JSON e importe em lotes de
~200 casos.

**Frente 2 — Protocolo Atualizado (histórico desde 2007).** O protocolo é um log cronológico
de ~16 mil linhas com data, cliente, serviço, NF e pagamento. O parsing está descrito na
skill `comprovacao-resultados`, seção 1.2. Cada entrada vira um `trabalho`; o cliente vira
um `caso` quando ainda não existir.

Ordem recomendada: frente 1 primeiro (dá a espinha dorsal com processo e pasta), frente 2
depois (preenche o histórico de trabalhos). Ao final, rode `$B stats` e confira os totais.

---

## Exportação

```bash
$B exportar --xlsx BASE_CASOS_SS.xlsx      # 4 abas: Casos, Partes, Trabalhos, Eventos
$B exportar --csv ./exportacao             # um CSV por tabela, separador ";", UTF-8 BOM
$B exportar --xlsx BASE.xlsx --csv ./exportacao
```

O XLSX sai com cabeçalho azul-marinho `1F3864`, filtros automáticos, painel congelado na
primeira linha e valores monetários como número (formato `#,##0.00`) — abre direto no Excel.

Suba o XLSX para o OneDrive depois de cada atualização relevante: é por ele que a equipe
consulta a base sem precisar do terminal.
