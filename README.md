# Mercado da Comunidade — Economia de Crafting RPG

Plataforma web multiusuário que simula o mercado de trocas de um servidor de RPG
estilo *West March*. Jogadores **coletam → forjam → encantam** itens ao longo de
timers e negociam **gold** num mercado compartilhado. A economia é gerada a partir
de 6 documentos-fonte (materiais, profissões, receitas e encantamentos) presentes
na raiz do projeto.

Uma conta pode ter **vários personagens**; gold e inventário pertencem ao
**personagem ativo** (trocável em *Configurações*).

## Stack

- **Flask** (app factory) + **Flask-SQLAlchemy** + **Flask-Login**
- **SQLite** (`game.db`, gerado pelo seed — não versionado)
- **Jinja2** + **JavaScript puro** (`fetch`) — sem framework de front-end

## Requisitos

- Python 3.11+ (testado em 3.14)
- Dependências em `requirements.txt`

## Setup (local)

```bash
# 1. instalar dependências
pip install -r requirements.txt

# 2. popular o banco (domínio + Wiki + 3 usuários de teste)
#    recria game.db do zero — pare o servidor antes de rodar de novo
python -m seed

# 3. subir o servidor de desenvolvimento
python run.py
```

Acesse **http://127.0.0.1:5000**.

## Usuários de teste

Criados automaticamente pelo `python -m seed`. Cada um começa com **5000 gold** e
uma profissão da fatia vertical (coletar → forjar → encantar):

| Login        | Senha      | Personagem            | Profissão   |
|--------------|------------|-----------------------|-------------|
| `mineiro`    | `senha123` | Thrain Mão-de-Pedra   | minerador   |
| `ferreiro`   | `senha123` | Durin Forjabarba      | ferreiro    |
| `encantador` | `senha123` | Elara Tecela-Arcana   | encantador  |

O `mineiro` já vem com estoque inicial de materiais para testar o inventário.

> Senhas simples de propósito — ambiente **local de desenvolvimento**, não use em produção.

## Modo debug / timers

Em `config.py`, `DEBUG_TIMER = True` faz cada etapa de criação levar **60 segundos**
(em vez de 7 dias reais), para testar a cadeia completa rapidamente.

## Status atual

Fatia vertical em construção:

- ✅ Núcleo: contas, login, múltiplos personagens, troca de personagem ativo
- ✅ Seed do domínio + Wiki (catálogo de itens em FTS5)
- ✅ **Coletar** (Minerador): página da profissão, job com timer, inventário
- 🚧 Mercado & Banco (Comprar / Banco)
- 🚧 **Forjar** (Ferreiro) e **Encantar** (Encantador)
- 🚧 Wiki (páginas de materiais + busca)

As abas *Comprar*, *Banco* e *Wiki* ainda não estão ligadas.
