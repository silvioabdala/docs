# RELATO DO CASO — estrutura e JSON de entrada

O RELATO DO CASO é o documento preliminar padrão da SS. Ele consolida, num só arquivo, a
identificação do processo, o que foi pedido, o resumo executivo, os quadros de números, o
histórico decisório e a situação atual. Serve de base para o parecer, os quesitos ou os
cálculos que vierem depois — e é o que permite retomar o caso meses adiante sem reler os autos.

## Seções

| # | Seção | Sempre? | Conteúdo |
|---|---|---|---|
| — | Título + subtítulo | sim | "RELATO DO CASO" + natureza da ação |
| 1 | Identificação | sim | Processo, foro, natureza, partes, perito, NPJ, valores, data |
| 2 | Trabalho solicitado | sim | O que o advogado pediu, escopo em tópicos, prazo |
| 3 | Resumo executivo | sim | Um parágrafo, máximo 8 linhas |
| 4 | Quadro resumo do processo | sim | Tabela item × descrição |
| 5 | Pedidos do autor | quando houver | O que o autor requer e com que fundamento |
| 6 | Quadros demonstrativos | quando houver números | Operações, valores, critérios |
| 7 | Decisões relevantes | quando houver | Um bloco por evento processual, em ordem |
| 8 | Situação atual | sim | Fase, o que já foi feito, o que está pendente |
| 9 | Próximos passos | sim | Ações e prazos |
| — | Fecho e assinaturas | sim | "É o relato." + local/data + assinaturas |

## Geração

```bash
node scripts/gerar_relato.js dados_caso.json "RELATO DO CASO - [CLIENTE].docx"
```

O script aplica o padrão visual SS integralmente (skill `parecer-ss`, seção 2): US Letter,
margens de 1", Arial, azul-marinho `1F3864`, cabeçalho, rodapé com CRC e contatos, tabelas
com header azul e linhas alternadas `F5F6FA`, bloco de assinaturas.

Requer a biblioteca `docx` (npm), já pré-instalada no ambiente das skills. Se `require('docx')`
falhar, instale só então.

## JSON de entrada

Todos os campos são opcionais exceto `cliente` e `identificacao`. Seções sem dados são
simplesmente omitidas do documento — não gere seção vazia nem escreva "não se aplica".

```json
{
  "cliente": "COMPANHIA AGROPECUÁRIA MONTE ALEGRE",
  "subtitulo": "Liquidação de sentença por arbitramento",
  "arquivo_saida": "RELATO DO CASO - COMPANHIA AGROPECUARIA MONTE ALEGRE.docx",

  "identificacao": {
    "PROCESSO": "6000679-12.2026.4.06.3805",
    "PROCESSO ORIGINÁRIO": "0001234-73.2006.4.01.3805/MG",
    "FORO": "Vara Única Cível da Comarca de São Sebastião do Paraíso (MG)",
    "NATUREZA": "Liquidação de sentença por arbitramento",
    "NPJ": "",
    "REQUERENTE": "Companhia Agropecuária Monte Alegre e Outros",
    "REQUERIDO": "Banco do Brasil S/A e União Federal",
    "PERITO": "Welber Fernandes Silva – CRC/MG 8.085.707",
    "VALOR INDICADO PELOS AUTORES": "R$ 54.036.307,55",
    "DATA DO RELATO": "02 de setembro de 2026"
  },

  "trabalho": "Elaboração de quesitos, conforme decisão do evento 28.",
  "escopo": [
    "Análise dos encargos contratuais das operações CRP nº 90/01126-0 e nº 93/00107-X",
    "Verificação do índice aplicado em abril de 1990 (Plano Collor)"
  ],
  "prazo": "15 dias — evento 37, vencimento em 04/09/2026",

  "resumo": "Trata-se de liquidação por arbitramento destinada a apurar ...",

  "quadro_resumo": [
    ["Tipo de ação", "Liquidação de sentença por arbitramento"],
    ["Valor indicado pelos autores", "R$ 54.036.307,55"],
    ["Principal tese do Banco", "Inexistência de crédito em favor dos liquidantes"],
    ["Situação atual", "Fase de produção de prova pericial, aguardando quesitos"]
  ],

  "pedidos_autor": "Os liquidantes requerem o processamento da liquidação ...",

  "quadros": [
    {
      "titulo": "Operações discutidas",
      "colunas": ["Operação", "Valor do aditivo", "Valor recalculado pelos autores", "Diferença"],
      "larguras": [2400, 2320, 2320, 2320],
      "linhas": [
        ["CRP nº 90/01126-0", "R$ 6.464.201,93", "R$ 1.742.996,87", "R$ 4.721.205,06"],
        ["Total", "R$ 7.876.000,00", "R$ 3.102.569,24", "R$ 4.773.430,76"]
      ]
    }
  ],

  "decisoes": [
    { "titulo": "Evento 28 – Nomeação de perito judicial",
      "texto": "O juízo reconheceu a complexidade técnica e nomeou perito ..." }
  ],

  "situacao_atual": "O processo encontra-se na fase de produção de prova pericial contábil ...",

  "proximos_passos": [
    "Protocolar quesitos até 04/09/2026",
    "Indicar assistente técnico do Banco do Brasil"
  ],

  "local_data": "Goiânia (GO), 02 de setembro de 2026."
}
```

Notas de preenchimento:

- `resumo`, `pedidos_autor` e `situacao_atual` aceitam string ou lista de strings (um
  parágrafo por item).
- `larguras` em DXA; a soma deve dar 9360 (largura útil da página). Se omitido, as colunas
  são divididas igualmente.
- Em `quadro_resumo` e nos `quadros`, a primeira coluna sai alinhada à esquerda; as demais,
  centralizadas.
- A última linha de um quadro pode ser o total — escreva "Total" na primeira coluna.
- `identificacao` preserva a ordem das chaves do JSON no documento.
