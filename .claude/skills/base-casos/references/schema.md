# Esquema da base de casos

SQLite. Quatro tabelas, chaves estrangeiras com `ON DELETE CASCADE`.
Campos `*_norm` são versões normalizadas (minúsculas sem acento, ou só dígitos) usadas
apenas para busca — não os edite manualmente.

## casos

| Campo | Tipo | Observação |
|---|---|---|
| `id` | INTEGER PK | |
| `numero_processo` | TEXT | formatado em CNJ quando tem 20 dígitos |
| `numero_norm` | TEXT | só dígitos — usado na busca |
| `cliente` | TEXT | obrigatório; nome da pasta no OneDrive |
| `cliente_norm` | TEXT | |
| `natureza` | TEXT | prorrogação rural, revisional, liquidação, embargos... |
| `foro` | TEXT | |
| `npj` | TEXT | número do processo jurídico do BB |
| `agencia` | TEXT | agência do Banco do Brasil |
| `escritorio` | TEXT | AJURE, NUJUR, escritório contratado |
| `advogado` | TEXT | quem solicitou o trabalho |
| `perito` | TEXT | perito judicial nomeado |
| `valor_causa` | REAL | |
| `status` | TEXT | ativo, sentenciado, acordo, recurso, arquivado, suspenso |
| `pasta_url` | TEXT | webUrl da pasta no OneDrive |
| `pasta_item_id` | TEXT | itemId do Graph, para `read_resource` |
| `observacoes` | TEXT | |
| `criado_em`, `atualizado_em` | TEXT | ISO 8601 |

Um caso por processo. Cliente com vários processos = vários casos com o mesmo `cliente`.

## partes

| Campo | Observação |
|---|---|
| `caso_id` | FK → casos |
| `nome`, `nome_norm` | |
| `cpf_cnpj`, `cpf_norm` | `cpf_norm` é só dígitos — 11 (CPF) ou 14 (CNPJ) |
| `papel` | autor, reu, terceiro, perito, assistente |

Duplicatas (mesmo nome + mesmo CPF no mesmo caso) são ignoradas na inserção.

## trabalhos

O que a SS entregou. Alimenta a linha do tempo e serve de base para a
skill `comprovacao-resultados`.

| Campo | Observação |
|---|---|
| `caso_id` | FK → casos |
| `data` | ISO (`AAAA-MM-DD`); a entrada aceita DD/MM/AAAA e DD.MM.AA |
| `tipo` | parecer, quesitos, calculos, impugnacao, relato do caso, atualizacao... |
| `titulo` | |
| `arquivo`, `url` | nome do arquivo e link no OneDrive |
| `nf`, `valor`, `pago` | faturamento |
| `observacoes`, `criado_em` | |

## eventos

Movimentação processual e prazos — o histórico do caso que não é trabalho da SS.

| Campo | Observação |
|---|---|
| `caso_id` | FK → casos |
| `data` | ISO |
| `tipo` | decisao, prazo, sentenca, acordo, laudo, audiencia, peticao |
| `descricao` | |
| `fonte` | autos, e-mail do advogado, consulta ao TJ |
| `url` | |

## Linha do tempo

`ver` funde `trabalhos` e `eventos` numa única lista ordenada por data. Registros sem data
vão para o fim. É essa lista que responde "o que aconteceu neste caso e quando".

## Índices

`numero_norm`, `cliente_norm`, `partes.cpf_norm`, `partes.nome_norm`, `trabalhos.data`,
`eventos.data`.

## Consulta direta em SQL

Para relatórios que a CLI não cobre:

```bash
sqlite3 ~/SS_BASE/base_casos.db "
  SELECT c.cliente, COUNT(t.id) AS trabalhos, MAX(t.data) AS ultimo
  FROM casos c LEFT JOIN trabalhos t ON t.caso_id = c.id
  GROUP BY c.id ORDER BY ultimo DESC LIMIT 20;"
```
