"""Entrypoint unico do seed:  python -m seed

Roda, nesta ordem:
  1. seed do dominio (profissoes, elementos, materiais, receitas, encantos) -> recria o schema
  2. seed da Wiki (catalogo de itens em FTS5)
  3. seed de 3 usuarios de teste (mineiro / ferreiro / encantador)

O passo 1 apaga e recria as tabelas, por isso os usuarios de teste sao
recriados por ultimo, deixando o banco pronto para testar localmente.
"""
from seed import seed_data, seed_wiki, seed_users

if __name__ == "__main__":
    seed_data.run()
    seed_wiki.run()
    seed_users.run()
