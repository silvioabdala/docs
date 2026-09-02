# Mapa do OneDrive/SharePoint — SS Assessoria Contábil

Conta: `sspericias@silvioabdala.com.br` (SS Pericias – Silvio).

**driveId:** `b!nXxAM5811U6vmc69WJ9xXVU7s_FYU4BJipXYBF4nHGC7w9dmCfr0S74RxrFcttdk`

---

## Pastas âncora

| Pasta | itemId | Conteúdo |
|---|---|---|
| `Trabalhos em Andamento-Processos` | `01E5WY6KJEEAL4ELO5DRCINTCJXTPB5QAL` | Uma subpasta por cliente — casos ativos |
| `Parecer` (Área de Trabalho) | `01E5WY6KLIJT5OO4WCHBG3FNYXOEBRTGYD` | Pareceres emitidos |
| `Parecer` (raiz Documents) | `01E5WY6KJPRCJFZKQI3ZEYF7RKMJQPFRCI` | Pareceres emitidos |

Caminho completo dos casos ativos:

```
COMPARTILHADA TRABALHOS/PROCESSOS EM ANDAMENTO/Trabalhos em Andamento-Processos/[CLIENTE]/
```

## Como navegar

```
# achar a pasta do cliente
sharepoint_folder_search(name="COMPANHIA AGROPECUÁRIA MONTE ALEGRE")

# listar o conteúdo de uma pasta ou ler um arquivo
read_resource(uri="file:///{driveId}/{itemId}")

# ler um documento longo em partes
read_resource(uri="file:///{driveId}/{itemId}", startPage=1, endPage=5)

# procurar por número de processo, NPJ ou termo
sharepoint_search(query="6000679-12.2026", fileType="docx")

# subir o entregável
sharepoint_upload_file(...)   # pasta datada DD.MM.AA dentro da pasta do caso
```

`sharepoint_folder_search` pagina de 50 em 50 (`nextOffset`). A busca por
"Trabalhos em Andamento-Processos" retorna dezenas de milhares de resultados porque casa
também com as subpastas — filtre pelo `webUrl` para pegar só o nível de cliente.

## Anatomia típica da pasta de um caso

Observada nos casos reais (Monte Alegre, Vanduir Pimenta de Lima):

```
[CLIENTE]/
├── [CLIENTE] [nº processo] - RELATO DO CASO.docx   ← documento preliminar da casa
├── DEMONSTRATIVOS - [CLIENTE].xlsx                 ← planilha consolidada
├── DD.MM.AA/                                       ← entrega datada (o trabalho do dia)
├── DADOS - [CLIENTE]/                              ← OneNote, links, informações da jurídica
├── CALCULOS/                                       ← memórias de cálculo
├── DADOS CONSOLIDADOS/
├── OPERAÇÕES - Slip[XXX]/                          ← extratos/slips das operações
├── PROCESSOS/                                      ← petições, decisões, laudos
├── TRABALHOS ANTERIORES/                           ← histórico de entregas
├── Arquivos/                                       ← documentação bruta
└── [TIPO] [nº processo]/                           ← ex.: "EMBARGOS 5000554-06", "EXECUÇÃO 5000311-62"
```

Nem toda pasta tem todas as subpastas. A presença de `RELATO DO CASO.docx` indica caso já
triado — leia-o antes de qualquer coisa.

Quando um cliente tem mais de um processo, há uma subpasta por processo, nomeada
`[TIPO] [nº abreviado]`. Cada uma vira um caso próprio na base, com o mesmo cliente.

## Onde fica a base de casos

O banco (`base_casos.db`) e seus exports **não** ficam no repositório git — contêm CPF e
dados de clientes. O canônico vive no OneDrive:

```
COMPARTILHADA TRABALHOS/BASE DE CASOS/base_casos.db
COMPARTILHADA TRABALHOS/BASE DE CASOS/BASE_CASOS_SS.xlsx
```

Ver `../../base-casos/SKILL.md`, seção "Onde o banco vive".
