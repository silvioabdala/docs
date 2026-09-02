---
name: novo-caso
description: >
  Abrir e processar um caso novo da SS Assessoria Contábil de ponta a ponta: localizar a pasta
  do cliente no OneDrive/SharePoint, ler os subsídios, identificar o que o advogado solicitou,
  produzir resumo executivo, gerar o RELATO DO CASO preliminar no padrão SS baseado em casos
  anteriores, montar as planilhas, revisar e registrar o caso na base com linha do tempo.
  Use esta skill sempre que o pedido for "caso novo", "novo caso", "abrir caso", "chegou um
  caso", "processar o caso [nome]", "analisa a pasta do [cliente]", "o advogado mandou um
  processo", ou quando o usuário apenas informar um nome de cliente ou número de processo
  esperando que o trabalho comece. Também acione quando pedirem "relato do caso", "triagem",
  "resumo do processo" ou "o que esse processo pede".
---

# Caso novo — pipeline SS Assessoria Contábil

Esta skill é o ponto de entrada de todo trabalho novo. Ela vai da pasta no OneDrive até o
documento preliminar entregue e o caso registrado na base.

**Regra de operação:** não pergunte ao usuário o que já está nos autos ou na pasta. Leia,
decida e entregue. Só pergunte quando duas leituras razoáveis levarem a trabalhos diferentes
(ex.: parecer de defesa vs. quesitos) e nada na pasta desempatar.

Skills que esta aciona: `parecer-ss` (padrão de redação e formatação), `base-casos` (registro
e consulta), `docx`, `xlsx`, `pdf`.

---

## Etapa 1 — Localizar e abrir a pasta do caso

Os casos vivem no OneDrive da SS. O mapa completo (driveId, caminhos, anatomia das pastas)
está em `references/mapa-onedrive.md`. Em resumo:

```
COMPARTILHADA TRABALHOS/PROCESSOS EM ANDAMENTO/Trabalhos em Andamento-Processos/[CLIENTE]/
```

Busca pelo nome do cliente:

```
sharepoint_folder_search(name="[NOME DO CLIENTE]")
```

Depois liste o conteúdo com `read_resource(uri="file:///{driveId}/{itemId}")`.

Se a busca por nome não achar, procure pelo número do processo:

```
sharepoint_search(query="[número do processo]")
```

**Se a pasta não existir**, o caso é realmente novo: siga com os arquivos que o advogado
enviou (e-mail, anexos) e registre em `pasta_url` o local onde a pasta será criada.

## Etapa 2 — Ler os subsídios e fazer a triagem

Leia tudo o que a pasta tiver, na ordem de maior densidade informativa:

1. **`[CLIENTE] [nº] - RELATO DO CASO.docx`** — se já existir, é a versão anterior. Leia
   primeiro: ele já traz identificação, resumo e histórico. O trabalho vira uma atualização,
   não um documento do zero.
2. **E-mail / carta do advogado** — é onde está o pedido. Extraia: número do processo, NPJ,
   prazo, o que foi solicitado, evento/decisão que originou o pedido.
3. **Pasta `PROCESSOS`** — petições, decisões, laudos.
4. **`DEMONSTRATIVOS - [CLIENTE].xlsx`**, pasta `CALCULOS`, pasta `DADOS CONSOLIDADOS` —
   números.
5. **`OPERAÇÕES - Slip...`, pasta `Arquivos`** — extratos e contratos das operações.
6. **Pasta `TRABALHOS ANTERIORES`** e pastas datadas `DD.MM.AA` — o que já foi entregue.

Ao final da leitura, escreva para si mesmo (não precisa mostrar ao usuário) a resposta a
três perguntas, que é a triagem:

| Pergunta | Onde costuma estar |
|---|---|
| O que o advogado pediu? | e-mail do advogado, decisão judicial citada |
| Qual o produto? (parecer, quesitos, cálculos, impugnação, documento elucidativo, assistência técnica) | o pedido + a fase processual |
| Qual o prazo? | decisão judicial / e-mail |

**Tipos de trabalho e a skill correspondente:**

| Produto | Como executar |
|---|---|
| Parecer técnico contábil (defesa) | skill `parecer-ss` |
| Quesitos ao perito judicial | esta skill, seção "Quesitos" abaixo |
| Cálculos / demonstrativos | skill `xlsx` + padrão de quadros do `parecer-ss` |
| Impugnação a laudo pericial | skill `parecer-ss`, estrutura adaptada |
| Documento elucidativo | RELATO DO CASO ampliado |
| Comprovação de resultados | skill `comprovacao-resultados` |

## Etapa 3 — Resumo executivo

Escreva **um parágrafo, no máximo 8 linhas**, respondendo: do que se trata a ação, o que o
autor alega, quanto ele pede, o que o Banco sustenta, em que fase está e o que precisa ser
feito agora. Sem adjetivos, sem preâmbulo, sem "trata-se de um caso interessante".

Este parágrafo é entregue ao usuário no chat **e** vira a seção "Resumo executivo" do RELATO
DO CASO.

## Etapa 4 — Documento preliminar: RELATO DO CASO

O RELATO DO CASO é o documento preliminar padrão da casa. Estrutura, campos e o JSON de
entrada estão em `references/relato-do-caso.md`.

Baseie-se em casos anteriores semelhantes: antes de escrever, procure na base
(`base-casos`) e no OneDrive um caso da mesma natureza e leia o RELATO dele. Reaproveite
estrutura, ordem dos quadros e vocabulário — nunca números.

Gere o DOCX:

```bash
node scripts/gerar_relato.js dados_caso.json "RELATO DO CASO - [CLIENTE].docx"
```

O script já aplica todo o padrão visual SS (Letter, Arial, azul-marinho `1F3864`,
cabeçalho, rodapé com CRC e endereço, tabelas com header azul e linhas alternadas,
bloco de assinaturas).

## Etapa 5 — Padrão SS (formatação e linguagem)

Formatação de página, cores, tabelas, cabeçalho, rodapé e assinaturas: **skill `parecer-ss`,
seção 2**. Não reinvente — os scripts desta skill já implementam o padrão.

Linguagem, em qualquer documento da casa:

- Terceira pessoa, impessoal. Nunca "eu analisei"; use "analisou-se", "verifica-se".
- Afirmativa e técnica. Sem advérbios de ênfase ("claramente", "obviamente").
- Todo número vem de documento. Cite a origem (CCB, extrato, evento dos autos).
- Referências normativas pelo nome completo na primeira menção (Decreto-Lei 167/67, MCR 6-1-1,
  Súmula 596/STF), abreviadas depois.
- Valores em R$ com separador de milhar e duas casas. Datas em DD/MM/AAAA.
- Nada de conclusão que os documentos não sustentem. Dado ausente é dado ausente.

## Etapa 6 — Planilhas

Sempre que houver operações, valores ou comparações, gere a planilha de apoio com a skill
`xlsx`, no padrão visual SS (header `1F3864`, texto branco, linhas alternadas `F5F6FA`,
filtros no cabeçalho, painel congelado, valores em `#,##0.00`).

Planilhas típicas por tipo de trabalho:

| Trabalho | Abas |
|---|---|
| Parecer de defesa | Operações, Encargos, Evolução do saldo |
| Quesitos | Operações, Pontos controvertidos |
| Cálculos | Memória de cálculo, Resumo, Comparativo (autor × SS × perito) |
| Impugnação a laudo | Comparativo (laudo × SS), Divergências |

Recalcule e verifique antes de entregar (skill `xlsx`).

## Etapa 7 — Revisão final

Rode a lista de `references/checklist-revisao.md` antes de qualquer entrega. Ela cobre
conferência de números contra a fonte, identificação processual, formatação e assinaturas.

## Etapa 8 — Registrar na base

Todo caso processado entra na base — é o que permite consultar depois por processo, CPF,
nome ou data. Use a skill `base-casos`:

```bash
python3 ../base-casos/scripts/ss_base.py caso add \
  --processo "[nº CNJ]" --cliente "[CLIENTE]" --natureza "[natureza]" \
  --foro "[foro]" --npj "[npj]" --escritorio "[advogado/NUJUR]" \
  --perito "[perito]" --valor-causa "[R$ ...]" --pasta-url "[webUrl da pasta]"

python3 ../base-casos/scripts/ss_base.py parte add --processo "[nº]" \
  --nome "[parte]" --cpf "[CPF/CNPJ]" --papel autor

python3 ../base-casos/scripts/ss_base.py trabalho add --processo "[nº]" \
  --data "[DD/MM/AAAA]" --tipo "[parecer|quesitos|calculos|...]" \
  --titulo "[título do documento]" --url "[link do arquivo no OneDrive]"
```

Registre também os eventos processuais relevantes (`evento add`) — é isso que forma a linha
do tempo consultável do caso.

## Etapa 9 — Entrega

1. Envie os arquivos ao usuário (`SendUserFile`).
2. Salve na pasta do caso no OneDrive, em pasta datada `DD.MM.AA`
   (`sharepoint_upload_file`), seguindo a convenção da casa.
3. Feche com o **status do caso em 3–4 linhas**: o que foi produzido, com base em quê, o que
   está pendente e qual o próximo prazo. Este bloco é o que o usuário guarda para retomar o
   caso depois sem reexplicar nada.

---

## Quesitos — estrutura

Quando o produto for quesitos ao perito judicial:

1. **Preâmbulo** — qualificação do Banco, processo, referência à decisão que abriu o prazo.
2. **Quesitos numerados**, agrupados por tema. Cada um deve ser fechado (resposta objetiva) e
   ancorado em documento dos autos. Temas recorrentes em crédito rural:
   - Identificação e evolução de cada operação (contratação, aditivos, saldos)
   - Encargos de normalidade pactuados em cada cédula
   - Fonte de recursos (controlado × não controlado) declarada na CCB
   - Índices de correção aplicados (em especial abril/1990 — Plano Collor)
   - Forma de capitalização pactuada e efetivamente praticada
   - Amortizações e pagamentos realizados
   - Saldo do PESA e aquisição dos CTNs
   - Divergências entre o laudo particular do autor e os documentos do Banco
3. **Indicação de assistente técnico** — nome, CRC, qualificação.
4. Fecho e assinaturas no padrão SS.

Formato: mesmo padrão visual do parecer (use `gerar_relato.js` como base de formatação ou
escreva script próprio seguindo `parecer-ss` seção 2).
