/**
 * gerar_relato.js — RELATO DO CASO no padrao visual SS Assessoria Contabil.
 *
 * Uso:  node gerar_relato.js dados.json ["ARQUIVO DE SAIDA.docx"]
 *
 * O JSON de entrada esta descrito em references/relato-do-caso.md.
 * Toda formatacao (Letter, Arial, azul-marinho 1F3864, cabecalho/rodape,
 * tabelas com header azul e linhas alternadas) segue a skill `parecer-ss`, secao 2.
 *
 * Requer a biblioteca `docx` (npm), ja pre-instalada no ambiente das skills.
 */

const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  AlignmentType, BorderStyle, WidthType, ShadingType, Header, Footer,
  HeadingLevel, VerticalAlign,
} = require("docx");

const AZUL = "1F3864";
const CINZA = "F5F6FA";
const PRETO = "000000";
const BRANCO = "FFFFFF";
const LARGURA_UTIL = 9360; // DXA

const dados = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const saida =
  process.argv[3] ||
  dados.arquivo_saida ||
  `RELATO DO CASO - ${(dados.cliente || "CLIENTE").toUpperCase()}.docx`;

// ------------------------------------------------------------------ helpers

const texto = (t, o = {}) =>
  new TextRun({
    text: t,
    font: "Arial",
    size: o.size || 24,
    bold: !!o.bold,
    italics: !!o.italics,
    color: o.color || PRETO,
  });

const corpo = (t, o = {}) =>
  new Paragraph({
    alignment: o.alignment || AlignmentType.JUSTIFIED,
    spacing: { line: 360, before: o.before || 0, after: o.after === undefined ? 120 : o.after },
    indent: o.semRecuo ? undefined : { firstLine: 720 },
    children: Array.isArray(t) ? t : [texto(t, o)],
  });

const tituloSecao = (t) =>
  new Paragraph({
    spacing: { before: 300, after: 200 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: AZUL } },
    children: [texto(t.toUpperCase(), { bold: true, size: 26, color: AZUL })],
  });

const subtitulo = (t) =>
  new Paragraph({
    spacing: { before: 240, after: 120 },
    children: [texto(t, { bold: true, size: 24, color: PRETO })],
  });

const rotuloValor = (rotulo, valor) =>
  new Paragraph({
    spacing: { line: 360, after: 60 },
    children: [texto(`${rotulo}: `, { bold: true }), texto(String(valor))],
  });

const celula = (conteudo, o = {}) =>
  new TableCell({
    width: { size: o.largura, type: WidthType.DXA },
    shading: { type: ShadingType.CLEAR, fill: o.fill || BRANCO, color: "auto" },
    verticalAlign: VerticalAlign.CENTER,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [
      new Paragraph({
        alignment: o.alignment || AlignmentType.CENTER,
        spacing: { line: 240 },
        children: [
          texto(conteudo === null || conteudo === undefined ? "" : String(conteudo), {
            bold: o.bold,
            size: o.size || 18,
            color: o.color || PRETO,
          }),
        ],
      }),
    ],
  });

/** Tabela padrao SS: header azul, linhas alternadas. */
function tabela(colunas, linhas, largurasOpt, alinhamentoPrimeira) {
  const n = colunas.length;
  const larguras =
    largurasOpt && largurasOpt.length === n
      ? largurasOpt
      : new Array(n).fill(Math.floor(LARGURA_UTIL / n));

  const cabecalho = new TableRow({
    tableHeader: true,
    children: colunas.map((c, i) =>
      celula(c, { largura: larguras[i], fill: AZUL, color: BRANCO, bold: true })
    ),
  });

  const corpoLinhas = linhas.map(
    (linha, li) =>
      new TableRow({
        children: linha.map((v, i) =>
          celula(v, {
            largura: larguras[i],
            fill: li % 2 === 1 ? CINZA : BRANCO,
            alignment:
              i === 0 && alinhamentoPrimeira ? AlignmentType.LEFT : AlignmentType.CENTER,
          })
        ),
      })
  );

  return new Table({
    columnWidths: larguras,
    width: { size: LARGURA_UTIL, type: WidthType.DXA },
    rows: [cabecalho, ...corpoLinhas],
  });
}

const espaco = () => new Paragraph({ spacing: { after: 120 }, children: [texto("")] });

// ------------------------------------------------------------------ cabecalho / rodape

const linhaContato = (t, o = {}) =>
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 0 },
    children: [texto(t, { size: 16, bold: !!o.bold, color: o.color || PRETO })],
  });

const cabecalho = new Header({
  children: [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 60 },
      border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: AZUL } },
      children: [texto("SS ASSESSORIA CONTÁBIL", { bold: true, size: 22, color: AZUL })],
    }),
  ],
});

const rodape = new Footer({
  children: [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 60, after: 0 },
      border: { top: { style: BorderStyle.SINGLE, size: 4, color: AZUL } },
      children: [
        texto("SS Assessoria Contábil – Sílvio Abdala – CRC/GO 017163/O", {
          bold: true, size: 16, color: AZUL,
        }),
      ],
    }),
    linhaContato("Rua 03, nº 906, apto. 801, Setor Oeste – Goiânia/GO – CEP: 74115-050"),
    linhaContato("62 3609.5368 / 64 99258.1106 / 62 98597.0707 – sspericias@hotmail.com"),
  ],
});

// ------------------------------------------------------------------ conteudo

const filhos = [];

// Titulo
filhos.push(
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 80 },
    children: [texto("RELATO DO CASO", { bold: true, size: 32, color: AZUL })],
  })
);
if (dados.subtitulo) {
  filhos.push(
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 240 },
      children: [texto(dados.subtitulo.toUpperCase(), { bold: true, size: 26, color: PRETO })],
    })
  );
}

// 1 - Identificacao
filhos.push(tituloSecao("1. Identificação"));
const ident = dados.identificacao || {};
Object.keys(ident).forEach((k) => {
  if (ident[k]) filhos.push(rotuloValor(k.toUpperCase(), ident[k]));
});

// 2 - Trabalho solicitado
if (dados.trabalho) {
  filhos.push(tituloSecao("2. Trabalho solicitado"));
  filhos.push(corpo(dados.trabalho));
  if (Array.isArray(dados.escopo) && dados.escopo.length) {
    filhos.push(subtitulo("Escopo do trabalho"));
    dados.escopo.forEach((item) =>
      filhos.push(
        new Paragraph({
          bullet: { level: 0 },
          spacing: { line: 360, after: 60 },
          children: [texto(item)],
        })
      )
    );
  }
  if (dados.prazo) filhos.push(rotuloValor("PRAZO", dados.prazo));
}

// 3 - Resumo executivo
if (dados.resumo) {
  filhos.push(tituloSecao("3. Resumo executivo"));
  (Array.isArray(dados.resumo) ? dados.resumo : [dados.resumo]).forEach((p) =>
    filhos.push(corpo(p))
  );
}

// 4 - Quadro resumo do processo
if (Array.isArray(dados.quadro_resumo) && dados.quadro_resumo.length) {
  filhos.push(tituloSecao("4. Quadro resumo do processo"));
  filhos.push(tabela(["ITEM", "DESCRIÇÃO"], dados.quadro_resumo, [2800, 6560], true));
  filhos.push(espaco());
}

// 5 - Pedidos do autor
if (dados.pedidos_autor) {
  filhos.push(tituloSecao("5. Pedidos do autor"));
  (Array.isArray(dados.pedidos_autor) ? dados.pedidos_autor : [dados.pedidos_autor]).forEach((p) =>
    filhos.push(corpo(p))
  );
}

// 6 - Quadros demonstrativos
if (Array.isArray(dados.quadros) && dados.quadros.length) {
  filhos.push(tituloSecao("6. Quadros demonstrativos"));
  dados.quadros.forEach((q) => {
    if (q.titulo) filhos.push(subtitulo(q.titulo));
    filhos.push(tabela(q.colunas, q.linhas, q.larguras, true));
    filhos.push(espaco());
  });
}

// 7 - Decisoes relevantes (linha do tempo)
if (Array.isArray(dados.decisoes) && dados.decisoes.length) {
  filhos.push(tituloSecao("7. Decisões relevantes"));
  dados.decisoes.forEach((d) => {
    filhos.push(subtitulo(d.titulo));
    filhos.push(corpo(d.texto));
  });
}

// 8 - Situacao atual
if (dados.situacao_atual) {
  filhos.push(tituloSecao("8. Situação atual do processo"));
  (Array.isArray(dados.situacao_atual) ? dados.situacao_atual : [dados.situacao_atual]).forEach(
    (p) => filhos.push(corpo(p))
  );
}

// 9 - Proximos passos
if (Array.isArray(dados.proximos_passos) && dados.proximos_passos.length) {
  filhos.push(tituloSecao("9. Próximos passos"));
  dados.proximos_passos.forEach((item) =>
    filhos.push(
      new Paragraph({
        bullet: { level: 0 },
        spacing: { line: 360, after: 60 },
        children: [texto(item)],
      })
    )
  );
}

// Fecho e assinaturas
filhos.push(espaco());
filhos.push(corpo("É o relato.", { semRecuo: true, alignment: AlignmentType.LEFT }));
if (dados.local_data) {
  filhos.push(corpo(dados.local_data, { semRecuo: true, alignment: AlignmentType.LEFT, after: 480 }));
}
filhos.push(
  new Table({
    columnWidths: [4680, 4680],
    width: { size: LARGURA_UTIL, type: WidthType.DXA },
    borders: {
      top: { style: BorderStyle.NONE }, bottom: { style: BorderStyle.NONE },
      left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE },
      insideHorizontal: { style: BorderStyle.NONE }, insideVertical: { style: BorderStyle.NONE },
    },
    rows: [
      new TableRow({
        children: [
          celula("________________________________", { largura: 4680, size: 20 }),
          celula("________________________________", { largura: 4680, size: 20 }),
        ],
      }),
      new TableRow({
        children: [
          celula("SÍLVIO DIAS ABDALA", { largura: 4680, bold: true, size: 20 }),
          celula("SÍLVIO ABDALA", { largura: 4680, bold: true, size: 20 }),
        ],
      }),
      new TableRow({
        children: [
          celula("CRA/GO 12.299", { largura: 4680, size: 20 }),
          celula("CRC/GO 017.161/O", { largura: 4680, size: 20 }),
        ],
      }),
    ],
  })
);

// ------------------------------------------------------------------ documento

const doc = new Document({
  styles: {
    default: {
      document: { run: { font: "Arial", size: 24, color: PRETO } },
    },
  },
  sections: [
    {
      properties: {
        page: {
          size: { width: 12240, height: 15840 }, // US Letter
          margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 },
        },
      },
      headers: { default: cabecalho },
      footers: { default: rodape },
      children: filhos,
    },
  ],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(saida, buf);
  console.log("Gerado: " + saida);
});
