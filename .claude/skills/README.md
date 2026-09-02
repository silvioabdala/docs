# Skills — sistema de casos da SS Assessoria Contábil

Duas skills que, juntas, cobrem o ciclo completo de um caso: da pasta no OneDrive até o
documento entregue e o caso registrado e consultável.

| Skill | O que faz |
|---|---|
| `novo-caso` | Pipeline de entrada: abre a pasta do caso no OneDrive, lê os subsídios, identifica o que o advogado pediu, produz resumo executivo, gera o RELATO DO CASO no padrão SS, monta planilhas, revisa, registra na base e entrega |
| `base-casos` | Base única de casos: consulta por processo, CPF/CNPJ, nome, data, escritório, status ou texto livre; linha do tempo por caso; exportação em XLSX/CSV |

Elas se apoiam nas skills que já existem na conta: `parecer-ss` (padrão de redação e
formatação), `comprovacao-resultados`, `docx`, `xlsx`, `pdf`.

## Como usar

Em sessões do Claude Code neste repositório, as skills são carregadas automaticamente
(`.claude/skills/`). Para usá-las também no chat do claude.ai, suba cada pasta como skill da
conta em **Configurações → Capacidades → Skills**.

Basta então dizer *"caso novo: Fazenda Santa Rita"* ou *"quais casos temos do CPF
123.456.789-00"* — as skills disparam pela descrição, sem comando.

## Dados de clientes ficam fora do git

O banco (`base_casos.db`), seus exports e qualquer documento de caso contêm CPF, CNPJ e
dados processuais. Nada disso entra neste repositório — só o código e as instruções.
O banco canônico vive no OneDrive da SS (`COMPARTILHADA TRABALHOS/BASE DE CASOS/`), e o
`.gitignore` na raiz bloqueia os padrões correspondentes.

## O que precisa de você

1. **Pasta de casos anteriores** — a skill já lê `Trabalhos em Andamento-Processos`. Se os
   modelos de referência estiverem em outra pasta, informe o caminho para eu incluir no mapa.
2. **Carga inicial da base** — é um lote grande (pastas do OneDrive + Protocolo Atualizado
   desde 2007). Roda uma vez, sob sua confirmação, e leva algumas horas de processamento.
3. **Local do banco no OneDrive** — sugerido `COMPARTILHADA TRABALHOS/BASE DE CASOS/`.
   Confirme ou indique outro.
