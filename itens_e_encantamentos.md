# Itens & Encantamentos — referencia completa

_Gerado de `seed/items_enchants_doc.py` (fonte: BaseTemplate + `enchant_rules` + `enchant_data`)._ O **tipo de encanto** de um item e o seu `base_type`; ele cai em uma destas **familias**, que decidem o que o Slot 1 faz e quanto custa.

## 1. Familias de encanto

| Familia | Slot 1 (bonus) | Custo bonus +1/+2/+3 | Slot 2 | Slot 3 | Encantavel? |
|---|---|---|---|---|---|
| **Arma** | +N acerto e dano fisico | 3 / 10 / 20 | Dados elementais (+Nd6) | Magia do elemento | Sim (3 slots) |
| **Foco** | +N ataque magico e CD | 3 / 10 / 20 | Dados elementais (+Nd6) | Magia do elemento | Sim (3 slots) |
| **Escudo** | +N CA | 3 / 10 / 20 | Resistencia a elemento | Magia + Imunidade a Critico | Sim (3 slots) |
| **Armadura (metal)** | +N CA | 6 / 20 / 24 | Resistencia / Evasao de Magia | Magia + Imunidade a Critico | Sim (3 slots) |
| **Vestimenta/Joia** | +N CA | 3 / 10 / 20 | Resistencia a elemento | Magia do elemento | Sim (3 slots) |
| **Municao** | +N (lote, so bonus) | 3 / 10 / 20 | — | — | Sim — lote |
| **Consumivel** | (nao encanta) | — | — | — | Nao |

> **Nota de design:** o custo de CA **6/20/24** so vale para `armadura`, `elmo` e `manoplas` (metal do Ferreiro). O **escudo** paga **3/10/20** de proposito (CA de escudo e barata — esta explicito no codigo). Ja as **vestimentas/joias de pano** (anel, cinto, capa, tabardo, asas...) tambem pagam **3/10/20**, mas isso e um *efeito colateral* de `WEARABLE_KINDS` so listar as 3 pecas de metal. Se quiser que elas custem como armadura, e so adiciona-las a `WEARABLE_KINDS`.

## 2. Catalogo de tipos de item

Cada `tipo` (= `base_type`) com a familia de encanto, o slot do corpo, a profissao que faz e o que o Slot 1 dá.

### Arma

| Tipo | Itens | Slot 1 | Slot corpo | Profissao(oes) | Encantavel |
|---|---|---|---|---|---|
| `arma` | 54 bases (ex.: Adaga, Alabarda, Arco Curto, Arco Gigante...) | +N acerto e dano (fisico) | Empunhadura | ferreiro, ferreiro,coureiro, ferreiro,coureiro,escultor, ferreiro,escultor, inventor | Sim (3 slots) |

### Foco

| Tipo | Itens | Slot 1 | Slot corpo | Profissao(oes) | Encantavel |
|---|---|---|---|---|---|
| `cajado` | Cajado | +N ataque magico e CD | Empunhadura | joalheiro,escultor | Sim (3 slots) |
| `carta` | Carta | +N ataque magico e CD | Foco | alfaiate | Sim (3 slots) |
| `druidico` | Simbolo Druidico | +N ataque magico e CD | Foco | escultor | Sim (3 slots) |
| `simbolo` | Simbolo Sagrado | +N ataque magico e CD | Foco | alfaiate,joalheiro | Sim (3 slots) |
| `varinha` | Varinha | +N ataque magico e CD | Empunhadura | joalheiro,escultor | Sim (3 slots) |

### Escudo

| Tipo | Itens | Slot 1 | Slot corpo | Profissao(oes) | Encantavel |
|---|---|---|---|---|---|
| `escudo` | Escudo | +N CA (defesa) | Empunhadura | ferreiro,coureiro,escultor | Sim (3 slots) |

### Armadura (metal)

| Tipo | Itens | Slot 1 | Slot corpo | Profissao(oes) | Encantavel |
|---|---|---|---|---|---|
| `armadura` | 12 bases (ex.: Armadura Acolchoada, Armadura de Couro, Brunea, Camisao de Malha...) | +N CA (defesa) | Peitoral | ferreiro, ferreiro,coureiro,escultor | Sim (3 slots) |
| `elmo` | Elmo | +N CA (defesa) | Cabeca | ferreiro | Sim (3 slots) |
| `manoplas` | Manoplas | +N CA (defesa) | Maos | ferreiro | Sim (3 slots) |

### Vestimenta/Joia

| Tipo | Itens | Slot 1 | Slot corpo | Profissao(oes) | Encantavel |
|---|---|---|---|---|---|
| `anel` | Anel | +N CA (defesa) | Dedo | joalheiro | Sim (3 slots) |
| `asas` | Asas | +N CA (defesa) | Costas | alfaiate | Sim (3 slots) |
| `botas` | Botas | +N CA (defesa) | Pes | coureiro | Sim (3 slots) |
| `bracadeira` | Bracadeiras | +N CA (defesa) | Bracos | coureiro | Sim (3 slots) |
| `brinco` | Brinco | +N CA (defesa) | Orelhas | joalheiro | Sim (3 slots) |
| `broche` | Broche | +N CA (defesa) | Peitoral | joalheiro | Sim (3 slots) |
| `capa` | Capa | +N CA (defesa) | Costas | alfaiate | Sim (3 slots) |
| `chapeu` | Chapeu | +N CA (defesa) | Cabeca | coureiro,alfaiate | Sim (3 slots) |
| `cinto` | Cinto | +N CA (defesa) | Cintura | coureiro | Sim (3 slots) |
| `colar` | Colar | +N CA (defesa) | Pescoco | joalheiro | Sim (3 slots) |
| `corrente` | Corrente | +N CA (defesa) | Pescoco | joalheiro | Sim (3 slots) |
| `lente` | Lente | +N CA (defesa) | Rosto | joalheiro | Sim (3 slots) |
| `luvas` | Luvas | +N CA (defesa) | Maos | coureiro,alfaiate | Sim (3 slots) |
| `manto` | Manto | +N CA (defesa) | Costas | alfaiate | Sim (3 slots) |
| `mascara` | Mascara | +N CA (defesa) | Rosto | coureiro,alfaiate | Sim (3 slots) |
| `oculos` | Oculos | +N CA (defesa) | Rosto | joalheiro,inventor | Sim (3 slots) |
| `roupa` | Roupa | +N CA (defesa) | Peitoral | alfaiate | Sim (3 slots) |
| `tabardo` | Tabardo | +N CA (defesa) | Peitoral | alfaiate | Sim (3 slots) |
| `tiara` | Tiara | +N CA (defesa) | Cabeca | joalheiro | Sim (3 slots) |

### Municao

| Tipo | Itens | Slot 1 | Slot corpo | Profissao(oes) | Encantavel |
|---|---|---|---|---|---|
| `flecha` | Flecha | +N acerto e dano (fisico) | — | escultor | Sim — em lote (so bonus) |
| `municao` | Municao | +N acerto e dano (fisico) | — | inventor | Sim — em lote (so bonus) |

### Consumivel

| Tipo | Itens | Slot 1 | Slot corpo | Profissao(oes) | Encantavel |
|---|---|---|---|---|---|
| `bomba` | Bomba de Barril | (nao encanta) | — | inventor | Nao (consumivel) |
| `granada` | Granada | (nao encanta) | — | inventor | Nao (consumivel) |
| `pergaminho` | Pergaminho | (nao encanta) | — | escriba | Nao (consumivel) |
| `pocao` | Pocao Filosofal, Pocao de Cura Menor, Pocao de Energia Nefasta | (nao encanta) | — | alquimista | Nao (consumivel) |

## 3. Encantamentos e custo (em PONTOS)

Cada item tem **3 slots**; cada slot e UMA escolha. A soma dos pontos nao pode passar o **teto do tier** (secao 5). Os custos:

### 3.1 Slot 1 — bonus

| Familia | +1 | +2 | +3 |
|---|---|---|---|
| Arma / Foco / Escudo / Vestimenta / Municao | 3 | 10 | 20 |
| Armadura (metal: armadura/elmo/manoplas) | 6 | 20 | 24 |

Alternativa de Slot 1 (so armadura/escudo): **Imunidade a Critico** = **6 pontos** (acertos criticos contra voce viram acertos normais; disponivel a partir do tier 1).

### 3.2 Slot 2 — efeito elemental

| Efeito | Custo | Onde | Observacao |
|---|---|---|---|
| Dado de dano elemental (cada +1d6) | 3 pts/dado | Arma, Foco | o elemento tem de estar no item |
| Resistencia a elemento | 4 pts | Escudo, Armadura, Vestimenta (tier 2+) | metade do dano daquele elemento |
| Evasao de Magia | 4 pts | so **armadura** com **Energia** (tier 2+) | meia salvaguarda de For/Con vs magia |

### 3.3 Slot 3 — magia (por circulo)

O item canaliza uma magia real do elemento escolhido (so se o elemento der magia; Normal nao da). Custo pelo **circulo** (= nivel da magia):

| Circulo | Truque (0) | 1o | 2o | 3o | 4o | 5o |
|---|---|---|---|---|---|---|
| Pontos | 2 | 3 | 6 | 10 | 14 | 20 |

## 4. O que cada familia libera por tier

### Arma

| Tier | Bonus max | Dados max | Resistencia | Magia ate | Defensivos |
|---|---|---|---|---|---|
| T1 | +1 | 1d6 | — | 1o circulo | — |
| T2 | +2 | 2d6 | — | 2o circulo | — |
| T3 | +2 | 2d6 | — | 3o circulo | — |
| T4 | +3 | 3d6 | — | 4o circulo | — |
| T5 | +3 | 3d6 | — | 5o circulo | — |

### Foco

| Tier | Bonus max | Dados max | Resistencia | Magia ate | Defensivos |
|---|---|---|---|---|---|
| T1 | +1 | 1d6 | — | 1o circulo | — |
| T2 | +2 | 2d6 | — | 2o circulo | — |
| T3 | +2 | 2d6 | — | 3o circulo | — |
| T4 | +3 | 3d6 | — | 4o circulo | — |
| T5 | +3 | 3d6 | — | 5o circulo | — |

### Escudo

| Tier | Bonus max | Dados max | Resistencia | Magia ate | Defensivos |
|---|---|---|---|---|---|
| T1 | +1 | — | — | 1o circulo | Imunidade a Critico |
| T2 | +1 | — | sim | 2o circulo | Imunidade a Critico |
| T3 | +2 | — | sim | 3o circulo | Imunidade a Critico |
| T4 | +3 | — | sim | 4o circulo | Imunidade a Critico |
| T5 | +3 | — | sim | 5o circulo | Imunidade a Critico |

### Armadura (metal)

| Tier | Bonus max | Dados max | Resistencia | Magia ate | Defensivos |
|---|---|---|---|---|---|
| T1 | — | — | — | 1o circulo | Imunidade a Critico |
| T2 | +1 | — | sim | 2o circulo | Imunidade a Critico, Evasao de Magia (c/ Energia) |
| T3 | +1 | — | sim | 3o circulo | Imunidade a Critico, Evasao de Magia (c/ Energia) |
| T4 | +2 | — | sim | 4o circulo | Imunidade a Critico, Evasao de Magia (c/ Energia) |
| T5 | +3 | — | sim | 5o circulo | Imunidade a Critico, Evasao de Magia (c/ Energia) |

### Vestimenta/Joia

| Tier | Bonus max | Dados max | Resistencia | Magia ate | Defensivos |
|---|---|---|---|---|---|
| T1 | — | — | — | 1o circulo | — |
| T2 | +1 | — | sim | 2o circulo | — |
| T3 | +1 | — | sim | 3o circulo | — |
| T4 | +2 | — | sim | 4o circulo | — |
| T5 | +3 | — | sim | 5o circulo | — |

### Municao

| Tier | Bonus max | Dados max | Resistencia | Magia ate | Defensivos |
|---|---|---|---|---|---|
| T1 | +1 | — | — | — | — |
| T2 | +2 | — | — | — | — |
| T3 | +2 | — | — | — | — |
| T4 | +3 | — | — | — | — |
| T5 | +3 | — | — | — | — |

## 5. Teto de pontos por tier

A soma dos 3 slots nao pode passar o teto. **Atunamento** sobe o teto ~25% (a folga serve, p.ex., para encaixar uma magia de circulo alto):

| Tier | Sem atunamento | Com atunamento |
|---|---|---|
| T1 (Incomum Menor) | 3 | 4 |
| T2 (Incomum Maior) | 10 | 13 |
| T3 (Raro Menor) | 16 | 20 |
| T4 (Raro Maior) | 24 | 30 |
| T5 (Muito Raro Menor) | 29 | 36 |

## 6. Apendice — magias por elemento x circulo (Slot 3)

A magia que o item canaliza vem do **elemento** dos materiais. Grade completa:

| Elemento | Truque (2pt) | 1o (3pt) | 2o (6pt) | 3o (10pt) | 4o (14pt) | 5o (20pt) |
|---|---|---|---|---|---|---|
| Fogo | Fire Bolt | Burning Hands | Scorching Ray | Fireball | Wall of Fire | Flame Strike |
| Gelo | Ray of Frost | Ice Knife | Snilloc's Snowball Swarm | Sleet Storm | Ice Storm | Cone of Cold |
| Eletrico | Shocking Grasp | Witch Bolt | Dragon's Breath | Lightning Bolt | Storm Sphere | Jallarzi's Storm of Radiance |
| Trovao | Thunderclap | Thunderwave | Shatter | Thunder Step | Call of the Wild | Destructive Wave |
| Acido | Acid Splash | Tasha's Caustic Brew | Melf's Acid Arrow | Creeping Rot | Vitriolic Sphere | Transmute Rock |
| Veneno | Poison Spray | Ray of Sickness | Protection from Poison | Stinking Cloud | Sickening Radiance | Cloudkill |
| Necrotico | Chill Touch | Inflict Wounds | Wither and Bloom | Vampiric Touch | Blight | Enervation |
| Radiante | Sacred Flame | Guiding Bolt | Moonbeam | Spirit Guardians | Guardian of Faith | Wall of Light |
| Psiquico | Mind Sliver | Dissonant Whispers | Hold Person | Intellect Fortress | Raulothim's Psychic Lance | Synaptic Static |
| Energia | Sorcerous Burst | Magic Missile | Spiritual Weapon | Counterspell | Otiluke's Resilient Sphere | Bigby's Hand |
