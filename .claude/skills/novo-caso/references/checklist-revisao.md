# Checklist de revisão final

Rode antes de entregar qualquer documento. Nada sai sem passar por aqui.

## 1. Números

- [ ] Todo valor do texto aparece igual no quadro correspondente
- [ ] Todo valor do quadro tem origem documental identificada (CCB, extrato, evento dos autos)
- [ ] Somas e totais conferem (recalcule; não confie no que foi digitado)
- [ ] Valores em R$ com separador de milhar e duas casas decimais
- [ ] Datas em DD/MM/AAAA, coerentes entre texto e quadros
- [ ] Taxas com a.m. e a.a. explicitados
- [ ] Nenhum número foi estimado, arredondado por conveniência ou preenchido "por analogia"

## 2. Identificação processual

- [ ] Número do processo no formato CNJ e conferido contra os autos
- [ ] Foro, natureza, NPJ e valor da causa corretos
- [ ] Nomes das partes grafados como nos autos, com CPF/CNPJ
- [ ] Perito judicial nomeado (nome e registro) quando houver
- [ ] Data do documento é a data real da entrega

## 3. Conteúdo

- [ ] O documento responde exatamente ao que o advogado pediu — nem menos, nem além
- [ ] O prazo está atendido e consta do documento
- [ ] Cada alegação do autor tem resposta ou está expressamente fora do escopo
- [ ] Fundamentos normativos citados corretamente (artigo, súmula, MCR)
- [ ] Conclusão decorre do que foi demonstrado; nenhuma afirmação sem lastro

## 4. Formatação (padrão SS)

- [ ] Página US Letter, margens de 1 polegada
- [ ] Arial 12 no corpo, justificado, entrelinhas 1,5
- [ ] Títulos de seção em Arial 13 negrito, azul `1F3864`, com borda inferior
- [ ] Cabeçalho "SS ASSESSORIA CONTÁBIL" presente
- [ ] Rodapé com CRC/GO 017163/O, endereço, telefones e e-mail
- [ ] Tabelas com header `1F3864`, texto branco, linhas alternadas `F5F6FA`
- [ ] Nenhuma célula preta (shading `CLEAR`, nunca `SOLID`)
- [ ] Bloco de assinaturas: Sílvio Dias Abdala (CRA/GO 12.299) e Sílvio Abdala (CRC/GO 017.161/O)
- [ ] Sem quebras de página no meio de tabela

## 5. Verificação visual

```bash
python /root/.claude/skills/docx/scripts/office/soffice.py --headless --convert-to pdf saida.docx
pdftoppm -jpeg -r 100 saida.pdf page
ls page-*.jpg    # leia cada imagem e confira cores, alinhamento e quebras
```

## 6. Planilhas

- [ ] Recalculada e sem erros (`scripts/recalc.py` da skill `xlsx`)
- [ ] Filtros no cabeçalho e painel congelado
- [ ] Nenhuma célula com valor "hardcoded" onde deveria haver fórmula
- [ ] Aba de resumo bate com a aba de detalhe

## 7. Registro e entrega

- [ ] Caso registrado/atualizado na base (`base-casos`)
- [ ] Partes com CPF/CNPJ cadastradas
- [ ] Trabalho registrado com data, tipo e link do arquivo
- [ ] Eventos processuais relevantes lançados na linha do tempo
- [ ] Arquivo salvo na pasta datada `DD.MM.AA` do caso no OneDrive
- [ ] Status do caso em 3–4 linhas entregue ao usuário
