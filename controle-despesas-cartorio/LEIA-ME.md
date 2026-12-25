# Despesas do Cartório — Trindade/GO

Controle de despesas do Cartório de Registro Civil e 3º Tabelionato de Notas de Trindade/GO.
Portal num único arquivo HTML (`index.html`). As despesas ficam **guardadas no sistema** e aparecem em todos os aparelhos da equipe.

Endereço: **https://despesas-cartorio-trindade.vercel.app**

## Primeiro uso (responsável pelo cartório)
1. Abra o endereço e toque em **Primeiro acesso? Criar minha conta**.
2. Confirme o e-mail (abra a mensagem recebida e toque no link).
3. Entre com e-mail e senha. **A primeira conta criada vira a do responsável (administrador).**

## Dar acesso à equipe
1. Cada pessoa abre o app e toca em **Primeiro acesso? Criar minha conta**.
2. O responsável abre **Equipe** e toca em **Liberar acesso**.
3. A pessoa toca em **Já fui liberado — entrar**.

Na tela **Equipe** também dá para bloquear o acesso de quem saiu e tornar outra pessoa administradora.

## Instalar como aplicativo
- **Android ou computador (Chrome/Edge):** toque em **Instalar o app** na tela inicial, ou menu do navegador (⋮) → **Instalar app**.
- **iPhone/iPad (Safari):** **Compartilhar** → **Adicionar à Tela de Início**.

## O que faz
- Lançar despesas, contas a pagar (vencidas em vermelho) e despesas fixas mensais.
- Relatório do mês ou do ano, por tipo de despesa, para imprimir.
- Planilha para o Excel e cópia completa em arquivo.
- **Importar uma cópia**: traz despesas lançadas na versão antiga (que ficavam só no aparelho). Ao entrar num aparelho que tem despesas antigas, o app oferece **Enviar para o sistema**.

## Técnico
- Banco: Supabase, projeto `despesas-cartorio-trindade` (região São Paulo), tabelas `despesas` e `membros` com segurança por linha: só membros liberados leem e gravam.
- Site: Vercel, projeto `despesas-cartorio-trindade` (equipe ssPericias).
