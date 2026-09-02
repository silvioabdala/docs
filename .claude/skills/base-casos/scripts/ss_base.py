#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ss_base.py — Base de casos da SS Assessoria Contabil.

Banco unico (SQLite) com todos os casos, partes, trabalhos e eventos.
Permite consultar por numero de processo, CPF/CNPJ, nome da parte, data do
trabalho, cliente, status e texto livre. Exporta para CSV e XLSX.

Somente biblioteca padrao do Python — nao exige instalacao de nada.

Local do banco (nesta ordem):
  1. --db CAMINHO
  2. variavel de ambiente SS_BASE_DB
  3. $SS_BASE_DIR/base_casos.db
  4. ~/SS_BASE/base_casos.db

O arquivo do banco NUNCA deve ser versionado em git — contem CPF e dados de
clientes. O canonico vive no OneDrive; o local e copia de trabalho.

Uso rapido:
  python3 ss_base.py init
  python3 ss_base.py caso add --processo 6000679-12.2026.4.06.3805 \
      --cliente "COMPANHIA AGROPECUARIA MONTE ALEGRE" --natureza "Liquidacao por arbitramento"
  python3 ss_base.py parte add --processo 6000679-12.2026.4.06.3805 \
      --nome "Ana Barbosa Vieira" --cpf 123.456.789-00 --papel autor
  python3 ss_base.py trabalho add --processo 6000679-12.2026.4.06.3805 \
      --data 01/09/2026 --tipo quesitos --titulo "Quesitos - evento 28"
  python3 ss_base.py buscar --cpf 12345678900
  python3 ss_base.py ver 6000679-12.2026.4.06.3805
  python3 ss_base.py exportar --xlsx BASE_CASOS_SS.xlsx
"""

import argparse
import csv
import datetime as dt
import json
import os
import re
import sqlite3
import sys
import unicodedata
import zipfile
from pathlib import Path

# ---------------------------------------------------------------- localizacao

def db_path(cli_value=None):
    if cli_value:
        return Path(cli_value).expanduser()
    if os.environ.get("SS_BASE_DB"):
        return Path(os.environ["SS_BASE_DB"]).expanduser()
    base_dir = os.environ.get("SS_BASE_DIR") or str(Path.home() / "SS_BASE")
    return Path(base_dir).expanduser() / "base_casos.db"


# ---------------------------------------------------------------- normalizacao

def so_digitos(valor):
    return re.sub(r"\D", "", valor or "")


def norm_texto(valor):
    """Minusculas, sem acento — para busca por nome."""
    if not valor:
        return ""
    s = unicodedata.normalize("NFKD", valor)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()


def norm_processo(valor):
    """Formata em CNJ quando tiver 20 digitos; devolve (exibicao, digitos)."""
    d = so_digitos(valor)
    if len(d) == 20:
        exib = "{}-{}.{}.{}.{}.{}".format(d[0:7], d[7:9], d[9:13], d[13], d[14:16], d[16:20])
        return exib, d
    return (valor or "").strip(), d


def norm_data(valor):
    """Aceita DD/MM/AAAA, DD.MM.AA, DD-MM-AAAA, AAAA-MM-DD. Devolve ISO ou ''."""
    if not valor:
        return ""
    v = valor.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        return v
    m = re.fullmatch(r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2}|\d{4})", v)
    if not m:
        return v  # guarda como veio; melhor que perder o dado
    dia, mes, ano = m.groups()
    ano = int(ano)
    if ano < 100:
        ano += 2000 if ano <= 60 else 1900
    try:
        return dt.date(ano, int(mes), int(dia)).isoformat()
    except ValueError:
        return v


def br_data(iso):
    if iso and re.fullmatch(r"\d{4}-\d{2}-\d{2}", iso):
        a, m, d = iso.split("-")
        return "{}/{}/{}".format(d, m, a)
    return iso or ""


def para_numero(valor):
    """'R$ 1.234.567,89' -> 1234567.89 ; devolve None se nao der."""
    if valor is None or valor == "":
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    s = str(valor)
    s = re.sub(r"[^\d,.\-]", "", s)
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def agora():
    return dt.datetime.now().isoformat(timespec="seconds")


# ---------------------------------------------------------------- esquema

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS casos (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    numero_processo   TEXT,
    numero_norm       TEXT,
    cliente           TEXT NOT NULL,
    cliente_norm      TEXT,
    natureza          TEXT,
    foro              TEXT,
    npj               TEXT,
    agencia           TEXT,
    escritorio        TEXT,
    advogado          TEXT,
    perito            TEXT,
    valor_causa       REAL,
    status            TEXT DEFAULT 'ativo',
    pasta_url         TEXT,
    pasta_item_id     TEXT,
    observacoes       TEXT,
    criado_em         TEXT,
    atualizado_em     TEXT
);

CREATE TABLE IF NOT EXISTS partes (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    caso_id   INTEGER NOT NULL REFERENCES casos(id) ON DELETE CASCADE,
    nome      TEXT NOT NULL,
    nome_norm TEXT,
    cpf_cnpj  TEXT,
    cpf_norm  TEXT,
    papel     TEXT
);

CREATE TABLE IF NOT EXISTS trabalhos (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    caso_id     INTEGER NOT NULL REFERENCES casos(id) ON DELETE CASCADE,
    data        TEXT,
    tipo        TEXT,
    titulo      TEXT,
    arquivo     TEXT,
    url         TEXT,
    nf          TEXT,
    valor       REAL,
    pago        TEXT,
    observacoes TEXT,
    criado_em   TEXT
);

CREATE TABLE IF NOT EXISTS eventos (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    caso_id   INTEGER NOT NULL REFERENCES casos(id) ON DELETE CASCADE,
    data      TEXT,
    tipo      TEXT,
    descricao TEXT,
    fonte     TEXT,
    url       TEXT,
    criado_em TEXT
);

CREATE INDEX IF NOT EXISTS ix_casos_numero    ON casos(numero_norm);
CREATE INDEX IF NOT EXISTS ix_casos_cliente   ON casos(cliente_norm);
CREATE INDEX IF NOT EXISTS ix_partes_cpf      ON partes(cpf_norm);
CREATE INDEX IF NOT EXISTS ix_partes_nome     ON partes(nome_norm);
CREATE INDEX IF NOT EXISTS ix_trabalhos_data  ON trabalhos(data);
CREATE INDEX IF NOT EXISTS ix_eventos_data    ON eventos(data);
"""


def conectar(path, criar=False):
    path = Path(path)
    if not path.exists() and not criar:
        sys.exit(
            "Banco nao encontrado em {}.\n"
            "Rode:  python3 ss_base.py init --db {}".format(path, path)
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path))
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


# ---------------------------------------------------------------- resolucao

def achar_caso(con, chave):
    """chave = id, numero de processo (qualquer formato) ou nome do cliente."""
    chave = (chave or "").strip()
    if not chave:
        return None
    if chave.isdigit() and len(chave) <= 6:
        r = con.execute("SELECT * FROM casos WHERE id = ?", (int(chave),)).fetchone()
        if r:
            return r
    d = so_digitos(chave)
    if d:
        r = con.execute("SELECT * FROM casos WHERE numero_norm = ?", (d,)).fetchone()
        if r:
            return r
    n = norm_texto(chave)
    linhas = con.execute(
        "SELECT * FROM casos WHERE cliente_norm LIKE ? ORDER BY id", ("%" + n + "%",)
    ).fetchall()
    if len(linhas) == 1:
        return linhas[0]
    if len(linhas) > 1:
        print("Mais de um caso corresponde a '{}':".format(chave), file=sys.stderr)
        for l in linhas[:20]:
            print("  id={}  {}  {}".format(l["id"], l["numero_processo"] or "-", l["cliente"]),
                  file=sys.stderr)
        sys.exit("Refine a busca ou use o id.")
    return None


def exigir_caso(con, chave):
    caso = achar_caso(con, chave)
    if not caso:
        sys.exit("Caso nao encontrado: {}".format(chave))
    return caso


# ---------------------------------------------------------------- gravacao

CAMPOS_CASO = [
    "numero_processo", "cliente", "natureza", "foro", "npj", "agencia",
    "escritorio", "advogado", "perito", "valor_causa", "status",
    "pasta_url", "pasta_item_id", "observacoes",
]


def upsert_caso(con, dados, silencioso=False):
    """dados: dict com chaves de CAMPOS_CASO. Casa por numero de processo ou cliente."""
    numero_exib, numero_norm = norm_processo(dados.get("numero_processo"))
    cliente = (dados.get("cliente") or "").strip()
    if not cliente and not numero_norm:
        raise ValueError("caso precisa de --cliente ou --processo")

    existente = None
    if numero_norm:
        existente = con.execute(
            "SELECT * FROM casos WHERE numero_norm = ?", (numero_norm,)
        ).fetchone()
    if existente is None and cliente and not numero_norm:
        existente = con.execute(
            "SELECT * FROM casos WHERE cliente_norm = ? AND (numero_norm IS NULL OR numero_norm = '')",
            (norm_texto(cliente),),
        ).fetchone()

    valores = {k: dados.get(k) for k in CAMPOS_CASO if dados.get(k) not in (None, "")}
    if numero_norm or numero_exib:
        valores["numero_processo"] = numero_exib
    if "valor_causa" in valores:
        valores["valor_causa"] = para_numero(valores["valor_causa"])

    if existente:
        if not valores:
            return existente["id"], "inalterado"
        sets = ", ".join("{} = ?".format(k) for k in valores)
        args = list(valores.values())
        extra = ", numero_norm = ?" if numero_norm else ""
        if numero_norm:
            args.append(numero_norm)
        if "cliente" in valores:
            extra += ", cliente_norm = ?"
            args.append(norm_texto(valores["cliente"]))
        args.append(agora())
        args.append(existente["id"])
        con.execute(
            "UPDATE casos SET {}{}, atualizado_em = ? WHERE id = ?".format(sets, extra), args
        )
        acao = "atualizado"
        caso_id = existente["id"]
    else:
        valores.setdefault("cliente", cliente)
        valores["numero_norm"] = numero_norm
        valores["cliente_norm"] = norm_texto(valores["cliente"])
        valores.setdefault("status", "ativo")
        valores["criado_em"] = agora()
        valores["atualizado_em"] = agora()
        cols = ", ".join(valores)
        marks = ", ".join("?" for _ in valores)
        cur = con.execute(
            "INSERT INTO casos ({}) VALUES ({})".format(cols, marks), list(valores.values())
        )
        acao = "criado"
        caso_id = cur.lastrowid
    con.commit()
    if not silencioso:
        print("caso {} (id={}) — {}".format(acao, caso_id, valores.get("cliente") or numero_exib))
    return caso_id, acao


def add_parte(con, caso_id, nome, cpf=None, papel=None, silencioso=False):
    nome = (nome or "").strip()
    if not nome:
        return None
    cpf_norm = so_digitos(cpf)
    ja = con.execute(
        "SELECT id FROM partes WHERE caso_id = ? AND nome_norm = ? AND IFNULL(cpf_norm,'') = ?",
        (caso_id, norm_texto(nome), cpf_norm),
    ).fetchone()
    if ja:
        return ja["id"]
    cur = con.execute(
        "INSERT INTO partes (caso_id, nome, nome_norm, cpf_cnpj, cpf_norm, papel)"
        " VALUES (?,?,?,?,?,?)",
        (caso_id, nome, norm_texto(nome), cpf or None, cpf_norm or None, papel),
    )
    con.commit()
    if not silencioso:
        print("parte adicionada (id={}): {}".format(cur.lastrowid, nome))
    return cur.lastrowid


def add_trabalho(con, caso_id, d, silencioso=False):
    cur = con.execute(
        "INSERT INTO trabalhos (caso_id, data, tipo, titulo, arquivo, url, nf, valor, pago,"
        " observacoes, criado_em) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (
            caso_id, norm_data(d.get("data")), d.get("tipo"), d.get("titulo"),
            d.get("arquivo"), d.get("url"), d.get("nf"), para_numero(d.get("valor")),
            d.get("pago"), d.get("observacoes"), agora(),
        ),
    )
    con.commit()
    if not silencioso:
        print("trabalho registrado (id={}): {} — {}".format(
            cur.lastrowid, br_data(norm_data(d.get("data"))), d.get("titulo") or d.get("tipo") or ""))
    return cur.lastrowid


def add_evento(con, caso_id, d, silencioso=False):
    cur = con.execute(
        "INSERT INTO eventos (caso_id, data, tipo, descricao, fonte, url, criado_em)"
        " VALUES (?,?,?,?,?,?,?)",
        (caso_id, norm_data(d.get("data")), d.get("tipo"), d.get("descricao"),
         d.get("fonte"), d.get("url"), agora()),
    )
    con.commit()
    if not silencioso:
        print("evento registrado (id={}): {} — {}".format(
            cur.lastrowid, br_data(norm_data(d.get("data"))), (d.get("descricao") or "")[:60]))
    return cur.lastrowid


# ---------------------------------------------------------------- consulta

def buscar(con, args):
    where, params = [], []

    if args.processo:
        d = so_digitos(args.processo)
        where.append("c.numero_norm LIKE ?")
        params.append("%" + d + "%")
    if args.cpf:
        d = so_digitos(args.cpf)
        where.append("EXISTS (SELECT 1 FROM partes p WHERE p.caso_id = c.id AND p.cpf_norm LIKE ?)")
        params.append("%" + d + "%")
    if args.nome:
        n = norm_texto(args.nome)
        where.append("(c.cliente_norm LIKE ? OR EXISTS "
                     "(SELECT 1 FROM partes p WHERE p.caso_id = c.id AND p.nome_norm LIKE ?))")
        params += ["%" + n + "%", "%" + n + "%"]
    if args.cliente:
        where.append("c.cliente_norm LIKE ?")
        params.append("%" + norm_texto(args.cliente) + "%")
    if args.status:
        where.append("LOWER(IFNULL(c.status,'')) = ?")
        params.append(args.status.lower())
    if args.escritorio:
        where.append("LOWER(IFNULL(c.escritorio,'')) LIKE ?")
        params.append("%" + args.escritorio.lower() + "%")
    if args.tipo:
        where.append("EXISTS (SELECT 1 FROM trabalhos t WHERE t.caso_id = c.id "
                     "AND LOWER(IFNULL(t.tipo,'')) LIKE ?)")
        params.append("%" + args.tipo.lower() + "%")
    if args.de:
        where.append("EXISTS (SELECT 1 FROM trabalhos t WHERE t.caso_id = c.id AND t.data >= ?)")
        params.append(norm_data(args.de))
    if args.ate:
        where.append("EXISTS (SELECT 1 FROM trabalhos t WHERE t.caso_id = c.id AND t.data <= ?)")
        params.append(norm_data(args.ate))
    if args.texto:
        t = "%" + norm_texto(args.texto) + "%"
        where.append(
            "(c.cliente_norm LIKE ? OR LOWER(IFNULL(c.natureza,'')) LIKE ?"
            " OR LOWER(IFNULL(c.foro,'')) LIKE ? OR LOWER(IFNULL(c.observacoes,'')) LIKE ?"
            " OR IFNULL(c.numero_norm,'') LIKE ?"
            " OR EXISTS (SELECT 1 FROM partes p WHERE p.caso_id = c.id AND p.nome_norm LIKE ?)"
            " OR EXISTS (SELECT 1 FROM trabalhos t WHERE t.caso_id = c.id"
            "            AND (LOWER(IFNULL(t.titulo,'')) LIKE ? OR LOWER(IFNULL(t.tipo,'')) LIKE ?))"
            " OR EXISTS (SELECT 1 FROM eventos e WHERE e.caso_id = c.id"
            "            AND LOWER(IFNULL(e.descricao,'')) LIKE ?))"
        )
        params += [t] * 9

    sql = "SELECT c.* FROM casos c"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY c.cliente COLLATE NOCASE LIMIT ?"
    params.append(args.limite)

    linhas = con.execute(sql, params).fetchall()
    return linhas


def linha_do_tempo(con, caso_id):
    itens = []
    for t in con.execute("SELECT * FROM trabalhos WHERE caso_id = ? ORDER BY data", (caso_id,)):
        itens.append({
            "data": t["data"], "origem": "trabalho",
            "descricao": " — ".join(x for x in [t["tipo"], t["titulo"]] if x),
            "url": t["url"] or t["arquivo"] or "",
        })
    for e in con.execute("SELECT * FROM eventos WHERE caso_id = ? ORDER BY data", (caso_id,)):
        itens.append({
            "data": e["data"], "origem": e["tipo"] or "evento",
            "descricao": e["descricao"] or "", "url": e["url"] or "",
        })
    itens.sort(key=lambda i: (i["data"] or "9999"))
    return itens


def cmd_ver(con, args):
    caso = exigir_caso(con, args.chave)
    partes = con.execute("SELECT * FROM partes WHERE caso_id = ? ORDER BY papel, nome",
                         (caso["id"],)).fetchall()
    tl = linha_do_tempo(con, caso["id"])

    if args.json:
        print(json.dumps({
            "caso": dict(caso),
            "partes": [dict(p) for p in partes],
            "linha_do_tempo": tl,
        }, ensure_ascii=False, indent=2))
        return

    print("=" * 78)
    print("CASO {}  |  {}".format(caso["id"], caso["cliente"]))
    print("=" * 78)
    for rot, campo in [("Processo", "numero_processo"), ("Natureza", "natureza"),
                       ("Foro", "foro"), ("NPJ", "npj"), ("Agencia BB", "agencia"),
                       ("Escritorio", "escritorio"), ("Advogado", "advogado"),
                       ("Perito", "perito"), ("Status", "status")]:
        if caso[campo]:
            print("{:<12}: {}".format(rot, caso[campo]))
    if caso["valor_causa"]:
        print("{:<12}: R$ {:,.2f}".format("Valor causa", caso["valor_causa"])
              .replace(",", "X").replace(".", ",").replace("X", "."))
    if caso["pasta_url"]:
        print("{:<12}: {}".format("Pasta", caso["pasta_url"]))
    if partes:
        print("\nPARTES")
        for p in partes:
            print("  [{}] {}{}".format(p["papel"] or "-", p["nome"],
                                       "  CPF/CNPJ {}".format(p["cpf_cnpj"]) if p["cpf_cnpj"] else ""))
    print("\nLINHA DO TEMPO")
    if not tl:
        print("  (sem registros)")
    for i in tl:
        print("  {:<12} {:<12} {}".format(br_data(i["data"]) or "s/data", i["origem"], i["descricao"]))
        if i["url"]:
            print("  {:<25} {}".format("", i["url"]))
    if caso["observacoes"]:
        print("\nOBSERVACOES\n  {}".format(caso["observacoes"]))


def cmd_buscar(con, args):
    linhas = buscar(con, args)
    if args.json:
        print(json.dumps([dict(l) for l in linhas], ensure_ascii=False, indent=2))
        return
    if not linhas:
        print("Nenhum caso encontrado.")
        return
    print("{:<5} {:<26} {:<38} {:<22} {}".format("ID", "PROCESSO", "CLIENTE", "NATUREZA", "STATUS"))
    print("-" * 110)
    for l in linhas:
        print("{:<5} {:<26} {:<38} {:<22} {}".format(
            l["id"], (l["numero_processo"] or "-")[:26], (l["cliente"] or "")[:38],
            (l["natureza"] or "")[:22], l["status"] or ""))
    print("\n{} caso(s).".format(len(linhas)))


def cmd_stats(con, args):
    q = lambda s: con.execute(s).fetchone()[0]
    print("Casos      : {}".format(q("SELECT COUNT(*) FROM casos")))
    print("Partes     : {}".format(q("SELECT COUNT(*) FROM partes")))
    print("Trabalhos  : {}".format(q("SELECT COUNT(*) FROM trabalhos")))
    print("Eventos    : {}".format(q("SELECT COUNT(*) FROM eventos")))
    print("Com CPF    : {}".format(q("SELECT COUNT(DISTINCT caso_id) FROM partes WHERE cpf_norm <> ''")))
    print("Com processo: {}".format(q("SELECT COUNT(*) FROM casos WHERE IFNULL(numero_norm,'') <> ''")))
    print("\nPor status:")
    for r in con.execute("SELECT IFNULL(status,'-') s, COUNT(*) n FROM casos GROUP BY s ORDER BY n DESC"):
        print("  {:<16} {}".format(r["s"], r["n"]))
    print("\nTrabalhos por ano:")
    for r in con.execute("SELECT substr(data,1,4) a, COUNT(*) n FROM trabalhos"
                         " WHERE data <> '' GROUP BY a ORDER BY a DESC LIMIT 15"):
        print("  {:<16} {}".format(r["a"], r["n"]))


# ---------------------------------------------------------------- importacao

def cmd_importar(con, args):
    dados = json.loads(Path(args.arquivo).read_text(encoding="utf-8"))
    if isinstance(dados, dict):
        dados = [dados]
    n_casos = n_partes = n_trab = n_ev = 0
    for item in dados:
        caso_id, _ = upsert_caso(con, item, silencioso=True)
        n_casos += 1
        for p in item.get("partes", []) or []:
            if add_parte(con, caso_id, p.get("nome"), p.get("cpf_cnpj") or p.get("cpf"),
                         p.get("papel"), silencioso=True):
                n_partes += 1
        for t in item.get("trabalhos", []) or []:
            add_trabalho(con, caso_id, t, silencioso=True)
            n_trab += 1
        for e in item.get("eventos", []) or []:
            add_evento(con, caso_id, e, silencioso=True)
            n_ev += 1
    print("Importado: {} caso(s), {} parte(s), {} trabalho(s), {} evento(s).".format(
        n_casos, n_partes, n_trab, n_ev))


# ---------------------------------------------------------------- exportacao

TABELAS_EXPORT = ["casos", "partes", "trabalhos", "eventos"]


def _linhas(con, tabela):
    cur = con.execute("SELECT * FROM {}".format(tabela))
    cols = [d[0] for d in cur.description]
    return cols, [list(r) for r in cur.fetchall()]


def exportar_csv(con, destino):
    destino = Path(destino).expanduser()
    destino.mkdir(parents=True, exist_ok=True)
    for t in TABELAS_EXPORT:
        cols, linhas = _linhas(con, t)
        caminho = destino / "{}.csv".format(t)
        with open(caminho, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh, delimiter=";")
            w.writerow(cols)
            w.writerows(linhas)
        print("{} ({} linhas)".format(caminho, len(linhas)))


# --- escritor XLSX minimo (stdlib) -------------------------------------------

def _esc(v):
    return (str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _col_letra(n):
    s = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _sheet_xml(cols, linhas):
    ncols = len(cols)
    partes = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
              '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
              '<sheetViews><sheetView workbookViewId="0">',
              '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>',
              '</sheetView></sheetViews>',
              '<cols>']
    for i, c in enumerate(cols, 1):
        largura = max(12, min(48, len(str(c)) + 6))
        partes.append('<col min="{0}" max="{0}" width="{1}" customWidth="1"/>'.format(i, largura))
    partes.append('</cols><sheetData>')

    partes.append('<row r="1">')
    for i, c in enumerate(cols, 1):
        partes.append('<c r="{}1" s="1" t="inlineStr"><is><t>{}</t></is></c>'.format(
            _col_letra(i), _esc(c)))
    partes.append('</row>')

    for ri, linha in enumerate(linhas, 2):
        partes.append('<row r="{}">'.format(ri))
        for ci, val in enumerate(linha, 1):
            ref = "{}{}".format(_col_letra(ci), ri)
            if val is None or val == "":
                continue
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                partes.append('<c r="{}" s="2"><v>{}</v></c>'.format(ref, val))
            else:
                partes.append('<c r="{}" s="0" t="inlineStr"><is><t>{}</t></is></c>'.format(
                    ref, _esc(val)))
        partes.append('</row>')

    partes.append('</sheetData>')
    partes.append('<autoFilter ref="A1:{}{}"/>'.format(_col_letra(ncols), max(1, len(linhas) + 1)))
    partes.append('</worksheet>')
    return "".join(partes)


STYLES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<numFmts count="1"><numFmt numFmtId="164" formatCode="#,##0.00"/></numFmts>
<fonts count="2">
<font><sz val="10"/><name val="Arial"/></font>
<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Arial"/></font>
</fonts>
<fills count="3">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF1F3864"/><bgColor indexed="64"/></patternFill></fill>
</fills>
<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="3">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1">
<alignment horizontal="center" vertical="center"/></xf>
<xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>"""


def exportar_xlsx(con, destino):
    destino = Path(destino).expanduser()
    destino.parent.mkdir(parents=True, exist_ok=True)
    abas = [(t.capitalize(), *_linhas(con, t)) for t in TABELAS_EXPORT]

    ct = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
          '<Default Extension="xml" ContentType="application/xml"/>',
          '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
          '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>']
    for i in range(1, len(abas) + 1):
        ct.append('<Override PartName="/xl/worksheets/sheet{}.xml" ContentType="application/vnd.'
                  'openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'.format(i))
    ct.append('</Types>')

    wb = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
          '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
          ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>']
    rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    for i, (nome, _, _) in enumerate(abas, 1):
        wb.append('<sheet name="{}" sheetId="{}" r:id="rId{}"/>'.format(_esc(nome), i, i))
        rels.append('<Relationship Id="rId{0}" Type="http://schemas.openxmlformats.org/'
                    'officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{0}.xml"/>'
                    .format(i))
    wb.append('</sheets></workbook>')
    rels.append('<Relationship Id="rId{}" Type="http://schemas.openxmlformats.org/'
                'officeDocument/2006/relationships/styles" Target="styles.xml"/>'.format(len(abas) + 1))
    rels.append('</Relationships>')

    root_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/'
                 '2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')

    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "".join(ct))
        z.writestr("_rels/.rels", root_rels)
        z.writestr("xl/workbook.xml", "".join(wb))
        z.writestr("xl/_rels/workbook.xml.rels", "".join(rels))
        z.writestr("xl/styles.xml", STYLES_XML)
        for i, (_, cols, linhas) in enumerate(abas, 1):
            z.writestr("xl/worksheets/sheet{}.xml".format(i), _sheet_xml(cols, linhas))

    total = sum(len(l) for _, _, l in abas)
    print("{} ({} linhas em {} abas)".format(destino, total, len(abas)))


def cmd_exportar(con, args):
    if not args.csv and not args.xlsx:
        sys.exit("Informe --csv DIRETORIO e/ou --xlsx ARQUIVO.xlsx")
    if args.csv:
        exportar_csv(con, args.csv)
    if args.xlsx:
        exportar_xlsx(con, args.xlsx)


# ---------------------------------------------------------------- CLI

def main():
    p = argparse.ArgumentParser(
        prog="ss_base.py", description="Base de casos — SS Assessoria Contabil")
    p.add_argument("--db", help="caminho do banco (default: $SS_BASE_DIR ou ~/SS_BASE/base_casos.db)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="cria o banco vazio")

    # caso
    pc = sub.add_parser("caso", help="cadastra/atualiza caso")
    pc.add_argument("acao", choices=["add", "upd"])
    for campo in ["processo", "cliente", "natureza", "foro", "npj", "agencia", "escritorio",
                  "advogado", "perito", "valor-causa", "status", "pasta-url", "pasta-item-id",
                  "observacoes"]:
        pc.add_argument("--" + campo)

    # parte
    pp = sub.add_parser("parte", help="adiciona parte ao caso")
    pp.add_argument("acao", choices=["add"])
    pp.add_argument("--processo", "--caso", dest="chave", required=True,
                    help="numero do processo, id ou nome do cliente")
    pp.add_argument("--nome", required=True)
    pp.add_argument("--cpf", help="CPF ou CNPJ")
    pp.add_argument("--papel", default="autor", help="autor, reu, terceiro, perito...")

    # trabalho
    pt = sub.add_parser("trabalho", help="registra trabalho entregue")
    pt.add_argument("acao", choices=["add"])
    pt.add_argument("--processo", "--caso", dest="chave", required=True)
    for campo in ["data", "tipo", "titulo", "arquivo", "url", "nf", "valor", "pago", "observacoes"]:
        pt.add_argument("--" + campo)

    # evento
    pe = sub.add_parser("evento", help="registra evento na linha do tempo")
    pe.add_argument("acao", choices=["add"])
    pe.add_argument("--processo", "--caso", dest="chave", required=True)
    for campo in ["data", "tipo", "descricao", "fonte", "url"]:
        pe.add_argument("--" + campo)

    # buscar
    pb = sub.add_parser("buscar", help="consulta a base")
    for campo in ["processo", "cpf", "nome", "cliente", "status", "escritorio", "tipo",
                  "de", "ate", "texto"]:
        pb.add_argument("--" + campo)
    pb.add_argument("--limite", type=int, default=100)
    pb.add_argument("--json", action="store_true")

    # ver
    pv = sub.add_parser("ver", help="dossie completo do caso com linha do tempo")
    pv.add_argument("chave", help="numero do processo, id ou nome do cliente")
    pv.add_argument("--json", action="store_true")

    # importar / exportar / stats
    pi = sub.add_parser("importar", help="carga em lote a partir de JSON")
    pi.add_argument("arquivo")

    px = sub.add_parser("exportar", help="exporta a base")
    px.add_argument("--csv", help="diretorio de destino")
    px.add_argument("--xlsx", help="arquivo .xlsx de destino")

    sub.add_parser("stats", help="resumo quantitativo da base")

    args = p.parse_args()
    caminho = db_path(args.db)

    if args.cmd == "init":
        con = conectar(caminho, criar=True)
        print("Banco pronto em {}".format(caminho))
        return

    con = conectar(caminho)

    if args.cmd == "caso":
        upsert_caso(con, {
            "numero_processo": args.processo, "cliente": args.cliente, "natureza": args.natureza,
            "foro": args.foro, "npj": args.npj, "agencia": args.agencia,
            "escritorio": args.escritorio, "advogado": args.advogado, "perito": args.perito,
            "valor_causa": args.valor_causa, "status": args.status,
            "pasta_url": args.pasta_url, "pasta_item_id": args.pasta_item_id,
            "observacoes": args.observacoes,
        })
    elif args.cmd == "parte":
        caso = exigir_caso(con, args.chave)
        add_parte(con, caso["id"], args.nome, args.cpf, args.papel)
    elif args.cmd == "trabalho":
        caso = exigir_caso(con, args.chave)
        add_trabalho(con, caso["id"], vars(args))
    elif args.cmd == "evento":
        caso = exigir_caso(con, args.chave)
        add_evento(con, caso["id"], vars(args))
    elif args.cmd == "buscar":
        cmd_buscar(con, args)
    elif args.cmd == "ver":
        cmd_ver(con, args)
    elif args.cmd == "importar":
        cmd_importar(con, args)
    elif args.cmd == "exportar":
        cmd_exportar(con, args)
    elif args.cmd == "stats":
        cmd_stats(con, args)


if __name__ == "__main__":
    main()
