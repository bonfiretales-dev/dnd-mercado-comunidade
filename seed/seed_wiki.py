"""Carrega `Items (1).csv` (catalogo de referencia D&D) numa tabela FTS5 para a Wiki.

FTS5 e um modulo de busca full-text embutido no SQLite. Como nao e um modelo
ORM, criamos a tabela virtual via SQL cru e inserimos em lote pela conexao DBAPI
(muito mais rapido que INSERTs um a um).

Rode depois de seed_data:  python -m seed.seed_wiki
"""
import os

from app import create_app
from app.extensions import db
from seed.parsers import read_csv_rows

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ITEMS_CSV = os.path.join(BASE, "Items (1).csv")

# colunas do CSV que viram colunas pesquisaveis/exibiveis da Wiki
COLUMNS = ["name", "source", "page", "rarity", "type", "attunement",
           "damage", "properties", "weight", "value", "text"]


def run(verbose=True):
    app = create_app()
    with app.app_context():
        raw = db.engine.raw_connection()
        try:
            cur = raw.cursor()
            cur.execute("DROP TABLE IF EXISTS item_reference")
            cols_sql = ", ".join(COLUMNS)
            cur.execute(f"CREATE VIRTUAL TABLE item_reference USING fts5({cols_sql})")

            placeholders = ", ".join("?" for _ in COLUMNS)
            insert_sql = f"INSERT INTO item_reference ({cols_sql}) VALUES ({placeholders})"

            batch, n = [], 0
            for row in read_csv_rows(ITEMS_CSV):
                # o DictReader usa o cabecalho original (Name, Source...); normaliza p/ minusculo
                norm = {k.strip().lower(): (v or "") for k, v in row.items() if k}
                batch.append(tuple(norm.get(c, "") for c in COLUMNS))
                if len(batch) >= 500:
                    cur.executemany(insert_sql, batch)
                    n += len(batch)
                    batch = []
            if batch:
                cur.executemany(insert_sql, batch)
                n += len(batch)
            raw.commit()
            if verbose:
                cnt = cur.execute("SELECT count(*) FROM item_reference").fetchone()[0]
                print(f"Wiki: item_reference carregada com {cnt} itens (inseridos: {n}).")
                # smoke de busca
                hits = cur.execute(
                    "SELECT name, rarity FROM item_reference WHERE item_reference MATCH ? LIMIT 3",
                    ("acid",)).fetchall()
                print("  busca 'acid' ->", [h[0] for h in hits])
        finally:
            raw.close()


if __name__ == "__main__":
    run()
