"""Leitores de .docx / .xlsx / .csv usando apenas a biblioteca padrao (zipfile + regex).

Evita dependencias como python-docx / openpyxl. Office Open XML e apenas um zip
de arquivos XML, entao lemos e limpamos as tags diretamente.
"""
import csv
import html
import re
import zipfile


# ----------------------------- DOCX -----------------------------
def docx_text(path):
    """Extrai o texto corrido de um .docx (paragrafos separados por \\n, tabs preservados)."""
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", errors="replace")
    xml = xml.replace("</w:p>", "\n").replace("<w:tab/>", "\t").replace("<w:br/>", "\n")
    text = html.unescape(re.sub(r"<[^>]+>", "", xml))
    # colapsa linhas em branco repetidas
    lines = [ln.rstrip() for ln in text.split("\n")]
    out, blank = [], False
    for ln in lines:
        if ln.strip() == "":
            if not blank:
                out.append("")
            blank = True
        else:
            out.append(ln)
            blank = False
    return "\n".join(out).strip()


def docx_tables(path):
    """Extrai tabelas de um .docx como lista de tabelas, cada uma lista de linhas (lista de celulas)."""
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", errors="replace")
    tables = []
    for tbl in re.findall(r"<w:tbl>.*?</w:tbl>", xml, re.S):
        rows = []
        for tr in re.findall(r"<w:tr\b.*?</w:tr>", tbl, re.S):
            cells = []
            for tc in re.findall(r"<w:tc>.*?</w:tc>", tc_block := tr, re.S):
                # texto de cada celula: junta os <w:t> (cuidado: [^>]* casaria <w:tcPr>,
                # <w:tbl> etc.; exige que o char apos "t" seja ">" ou espaco)
                txt = "".join(re.findall(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>", tc, re.S))
                cells.append(html.unescape(re.sub(r"\s+", " ", txt)).strip())
            if cells:
                rows.append(cells)
        if rows:
            tables.append(rows)
    return tables


# ----------------------------- XLSX -----------------------------
def _attrs(tag):
    return dict(re.findall(r'([\w:]+)="([^"]*)"', tag))


def _col_to_idx(col):
    n = 0
    for ch in col:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def _load_shared(z):
    try:
        xml = z.read("xl/sharedStrings.xml").decode("utf-8", "replace")
    except KeyError:
        return []
    out = []
    for si in re.split(r"<si>", xml)[1:]:
        si = si.split("</si>")[0]
        out.append(html.unescape("".join(re.findall(r"<t[^>]*>(.*?)</t>", si, re.S))))
    return out


def _sheet_map(z):
    """Mapeia nome da aba -> caminho do xml (respeitando a ordem das abas)."""
    wb = z.read("xl/workbook.xml").decode("utf-8", "replace")
    rels = z.read("xl/_rels/workbook.xml.rels").decode("utf-8", "replace")
    rel_map = {}
    for tag in re.findall(r"<Relationship\b[^>]*?/?>", rels):
        a = _attrs(tag)
        if "Id" in a and "Target" in a:
            rel_map[a["Id"]] = a["Target"]
    out = []  # lista de (nome, caminho) preservando ordem
    for tag in re.findall(r"<sheet\b[^>]*?/?>", wb):
        a = _attrs(tag)
        name = html.unescape(a.get("name", ""))
        rid = a.get("r:id") or a.get("id") or ""
        target = rel_map.get(rid, "")
        if target:
            target = target.lstrip("/") if target.startswith("/") else "xl/" + target.lstrip("./")
        out.append((name, target))
    return out


def _parse_sheet(xml, shared):
    grid = []
    for row in re.findall(r"<row\b[^>]*>.*?</row>", xml, re.S):
        cells = re.findall(r"<c\b([^>]*)>(.*?)</c>", row, re.S)
        rowdata, maxc = {}, -1
        for attrs, inner in cells:
            rref = re.search(r'r="([A-Z]+)\d+"', attrs)
            t = re.search(r't="([^"]*)"', attrs)
            col = _col_to_idx(rref.group(1)) if rref else 0
            typ = t.group(1) if t else None
            val = ""
            if typ == "inlineStr":
                val = html.unescape("".join(re.findall(r"<t[^>]*>(.*?)</t>", inner, re.S)))
            else:
                v = re.search(r"<v>(.*?)</v>", inner, re.S)
                if v:
                    raw = html.unescape(v.group(1))
                    if typ == "s" and raw.isdigit() and int(raw) < len(shared):
                        val = shared[int(raw)]
                    else:
                        val = raw
            rowdata[col] = val.strip()
            maxc = max(maxc, col)
        grid.append([rowdata.get(i, "") for i in range(maxc + 1)])
    return grid


def read_xlsx(path):
    """Retorna dict {nome_da_aba: [[celulas...], ...]}."""
    with zipfile.ZipFile(path) as z:
        shared = _load_shared(z)
        result = {}
        for name, target in _sheet_map(z):
            if not target:
                continue
            try:
                xml = z.read(target).decode("utf-8", "replace")
            except KeyError:
                continue
            result[name] = _parse_sheet(xml, shared)
    return result


# ----------------------------- CSV -----------------------------
def read_csv_rows(path, limit=None):
    """Le um CSV grande (gera linhas como dicts pelo cabecalho)."""
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            if limit is not None and i >= limit:
                break
            yield row
