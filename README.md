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
- **SQLite** (`game.db`) — **já vem versionado** com uma demo pronta; recriável com `python -m seed`
- **Jinja2** + **JavaScript puro** (`fetch`) — sem framework de front-end

## Requisitos

- Python 3.11+ (testado em 3.14)
- Dependências em `requirements.txt`

## Setup (local)

```bash
# 1. instalar dependências
pip install -r requirements.txt

# 2. subir o servidor de desenvolvimento
python run.py
```

O **`game.db` já vem pronto no repositório** (domínio + Wiki + 4 usuários de teste),
então é só subir o servidor. Se quiser **recriar o banco do zero** (apaga tudo e
re-semeia), rode `python -m seed` com o servidor parado.

Acesse **http://127.0.0.1:5000**.

## Usuários de teste

Já vêm prontos no `game.db` versionado (ou recriados por `python -m seed`). **A senha
de todas as contas é `senha123`.** Os três primeiros começam com **5000 gold** e uma
profissão da fatia vertical (coletar → forjar → encantar); o `frost` é a conta de
**debug** (nível 20, todas as profissões, ferramentas de teste no *Configurações*):

| Login        | Senha      | Personagem            | Profissão / papel              |
|--------------|------------|-----------------------|--------------------------------|
| `mineiro`    | `senha123` | Thrain Mão-de-Pedra   | minerador                      |
| `ferreiro`   | `senha123` | Durin Forjabarba      | ferreiro                       |
| `encantador` | `senha123` | Elara Tecela-Arcana   | encantador                     |
| `frost`      | `senha123` | Frost                 | **debug** — nível 20, todas as profissões |

O `mineiro` já vem com estoque inicial de materiais para testar o inventário.

> Senhas simples de propósito — ambiente **local de desenvolvimento**, não use em produção.

## Modo debug / timers

Em `config.py`, `DEBUG_TIMER = True` faz cada etapa de criação levar **60 segundos**
(em vez de 7 dias reais), para testar a cadeia completa rapidamente.

## Status atual

O jogo está **jogável de ponta a ponta** (coletar → forjar → encantar → negociar):

- ✅ **Núcleo:** contas, login, múltiplos personagens por conta, troca de personagem ativo, atributos/proficiência e classes/conjuração (base do Escriba, com multiclasse e Marca Dracônica)
- ✅ **Coletar:** 4 profissões de coleta (Minerador, Lenhador, Herbalista, Caçador) com trava por nível/score, rendimento por rank e timers
- ✅ **Forjar / criar:** 8 profissões de artesão (Ferreiro, Coureiro, Alfaiate, Joalheiro, Escultor, Inventor, Alquimista, Escriba) — **101 bases** no catálogo (armas, armaduras, escudos, vestíveis, joias, focos, armas de fogo, munição, consumíveis, pergaminhos, poções) com seleção explícita dos 3 materiais
- ✅ **Encantar:** 3 slots com sistema de pontos/teto por tier — bônus físico/mágico/CA, dados elementais, resistência, evasão, imunidade a crítico, **60 magias reais** (elemento × círculo) e atunamento
- ✅ **Materiais:** grade cheia elemento × tier em cada profissão de coleta (**295 materiais**, todos com nome e descrição únicos)
- ✅ **Mercado:** venda a preço de sistema, compra / quick-buy, comprar materiais, e **pedidos de compra** (quadro "procura-se" + auto-match no anúncio) com filtros por array de elementos (manufaturado) ou bônus + slots (encantado)
- ✅ **Banco** e **Wiki** (catálogo em FTS5 com ~2.200 itens, materiais, encantamentos e "a conta" dos custos)

**Simplificações de MVP (ganchos para o futuro):** os *slots de corpo* dos itens são só classificação (não há mecânica de equipar na ficha); atributos/proficiência ainda não escalam o craft (variáveis prontas, não consumidas); os timers reais de 7 dias rodam em 60 s no modo debug.

Referências geradas na raiz do projeto: `itens_e_encantamentos.md` (tipos × encantos × custos), `grade_elemento_tier.md` (materiais por elemento × tier × profissão), além de `materiais_gerados.md` e `espolios_caca.md`.
