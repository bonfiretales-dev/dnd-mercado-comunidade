"""Espolios de Caca do Cacador — criaturas inventadas (alta fantasia, estilo Monster Hunter).

O Cacador ESCOLHE a criatura e colhe em quantidade ("vem de monte"; sao criaturas pequenas).
Cada criatura larga materiais de coleta nos papeis:
  - neutro: OSSO (estrutural, Normal) ou PELE/COURO (a pele/couro abastece o Coureiro);
  - especifico: uma PARTE com elemento (ex.: glandula ignea -> Fogo).
O papel REAGENTE nao vem do Cacador (e exclusivo do Herbalista).

Schema espelha `Folha1` da planilha de materiais (Nome/Raridade/Afinidade/Descricao/efeito/Locais).
Fonte unica de verdade: o seed (`seed_data.seed_creature_materials`) e a wiki (`write_doc`).
Curadoria — ponto natural de contribuicao (criar novas criaturas/elementos aqui).
"""

TIER_RARITY = {1: "Incomum", 2: "Incomum", 3: "Raro", 4: "Raro", 5: "Muito Raro"}

# Cada entrada e UM material largado por uma criatura. Campos:
#   creature : nome da fera (flavor; nao vira registro proprio)
#   tier     : 1..6
#   name     : nome do material (vira o Material)
#   role     : 'neutro' (osso/couro) | 'especifico' (parte elemental)
#   element  : elemento do material ('Normal' p/ ossos/couros estruturais)
#   affinity : familia (flavor; aparece no "feito de")
#   lore     : descricao curta
#   effect   : efeito sensorial/tematico (sem mecanica)
#   locais   : habitat
CREATURE_MATERIALS = [
    # ---------- Estruturais: OSSOS (neutro, Normal) ----------
    {"creature": "Javali-das-Cerdas", "tier": 1, "name": "Osso de Javali", "role": "neutro",
     "element": "Normal", "affinity": "Besta",
     "lore": "Ossos densos de um javali selvagem, comuns nas matas baixas.",
     "effect": "Base rustica e resistente para cabos e estruturas.", "locais": "Florestas, charcos"},
    {"creature": "Alce-Petreo", "tier": 3, "name": "Osso Petreo de Alce", "role": "neutro",
     "element": "Normal", "affinity": "Besta",
     "lore": "Ossos mineralizados de um alce que pasta em encostas rochosas.",
     "effect": "Duro como pedra; aceita talhe pesado sem lascar.", "locais": "Serras, planaltos"},
    {"creature": "Mamute-Anciao", "tier": 5, "name": "Presa de Mamute Anciao", "role": "neutro",
     "element": "Normal", "affinity": "Marfim",
     "lore": "Presa milenar de um mamute das tundras, grossa como um tronco.",
     "effect": "Marfim nobre, leve e resistentissimo ao impacto.", "locais": "Tundras, geleiras"},

    # ---------- Estruturais: COUROS (neutro, Normal) — materia do Coureiro ----------
    {"creature": "Lagarto-Pardo", "tier": 1, "name": "Couro de Lagarto", "role": "neutro",
     "element": "Normal", "affinity": "Couro",
     "lore": "Pele escamosa e flexivel de um lagarto comum de pedreiras.",
     "effect": "Couro leve, facil de curtir e moldar.", "locais": "Pedreiras, ruinas"},
    {"creature": "Urso-Negro", "tier": 2, "name": "Couro de Urso", "role": "neutro",
     "element": "Normal", "affinity": "Couro",
     "lore": "Pele espessa e quente de um urso das cavernas.",
     "effect": "Couro medio com otimo isolamento termico.", "locais": "Cavernas, bosques frios"},
    {"creature": "Crocodilo-Couracado", "tier": 4, "name": "Couro Couracado", "role": "neutro",
     "element": "Normal", "affinity": "Couro",
     "lore": "Placas de couro de um crocodilo gigante dos pantanos.",
     "effect": "Couro pesado, quase uma armadura natural.", "locais": "Pantanos, deltas"},
    {"creature": "Dragonete-Ancestral", "tier": 6, "name": "Couro Draconico", "role": "neutro",
     "element": "Normal", "affinity": "Escama",
     "lore": "Escamas sobrepostas de um dragonete ancestral, quase indestrutiveis.",
     "effect": "Couro lendario: leve, flexivel e resiste a chamas.", "locais": "Vulcoes, covis antigos"},

    # ---------- Partes ELEMENTAIS (especifico) ----------
    {"creature": "Lagartixa-Brasa", "tier": 1, "name": "Glandula de Fagulha", "role": "especifico",
     "element": "Fogo", "affinity": "Igneo",
     "lore": "Pequena glandula que faz a lagartixa soltar fagulhas ao fugir.",
     "effect": "Esquenta na mao e exala um leve cheiro de enxofre.", "locais": "Desertos, fornalhas naturais"},
    {"creature": "Lebre-Geada", "tier": 1, "name": "Sangue Gelido de Lebre", "role": "especifico",
     "element": "Gelo", "affinity": "Glacial",
     "lore": "O sangue desta lebre nao congela nem no frio mais extremo.",
     "effect": "Gela ao toque e condensa orvalho ao redor.", "locais": "Campos nevados"},
    {"creature": "Esquilo-Faisca", "tier": 2, "name": "Saco Eletrico", "role": "especifico",
     "element": "Eletrico", "affinity": "Tempestade",
     "lore": "Orgao que acumula estatica enquanto o bicho salta entre galhos.",
     "effect": "Solta pequenos choques e cheiro de ozonio.", "locais": "Bosques de altitude"},
    {"creature": "Sapo-Vesicula", "tier": 2, "name": "Vesicula de Sapo", "role": "especifico",
     "element": "Veneno", "affinity": "Toxico",
     "lore": "Bolsa de veneno de um sapo de varzea, inchada e mole.",
     "effect": "Goteja um muco que irrita a pele.", "locais": "Varzeas, brejos"},
    {"creature": "Lesma-Corrosiva", "tier": 2, "name": "Bile Corrosiva", "role": "especifico",
     "element": "Acido", "affinity": "Corrosivo",
     "lore": "Com esta bile a lesma dissolve a pedra por onde passa.",
     "effect": "Corroi metal devagar e fumega no ar.", "locais": "Cavernas umidas"},
    {"creature": "Corvo-Sudario", "tier": 3, "name": "Coracao Sombrio de Corvo", "role": "especifico",
     "element": "Necrotico", "affinity": "Funebre",
     "lore": "Coracao de um corvo que ronda campos de batalha esquecidos.",
     "effect": "Pulsa com um frio que apaga as velas por perto.", "locais": "Necropoles, campos de batalha"},
    {"creature": "Cervo-Aurora", "tier": 3, "name": "Glandula Radiante", "role": "especifico",
     "element": "Radiante", "affinity": "Celeste",
     "lore": "Glandula sob a galhada que reluz ao primeiro raio do amanhecer.",
     "effect": "Emite uma luz dourada e morna no escuro.", "locais": "Clareiras sagradas"},
    {"creature": "Polvo-Vidente", "tier": 3, "name": "Ganglio Vidente", "role": "especifico",
     "element": "Psiquico", "affinity": "Onirico",
     "lore": "Tecido nervoso de um polvo que parece prever os ataques.",
     "effect": "Provoca um zumbido leve na mente de quem o segura.", "locais": "Recifes profundos"},
    {"creature": "Carneiro-Trovao", "tier": 4, "name": "Bexiga Trovejante", "role": "especifico",
     "element": "Trovao", "affinity": "Ressonante",
     "lore": "Quando o carneiro marra, esta bexiga estoura como um trovao.",
     "effect": "Estala com um som grave e seco ao ser apertada.", "locais": "Penhascos ventosos"},
    {"creature": "Falcao-Arcano", "tier": 4, "name": "Nucleo Etereo", "role": "especifico",
     "element": "Energia", "affinity": "Arcano",
     "lore": "Cristaliza-se no peito de aves que cruzam correntes magicas.",
     "effect": "Vibra baixinho com energia arcana pura.", "locais": "Tempestades de mana"},
    {"creature": "Salamandra-Vulcanica", "tier": 5, "name": "Glandula Magmatica", "role": "especifico",
     "element": "Fogo", "affinity": "Igneo",
     "lore": "Reservatorio de lava viva de uma salamandra de cratera.",
     "effect": "Brilha em brasa constante e nunca esfria.", "locais": "Crateras, rios de lava"},
    {"creature": "Urso-Glacial", "tier": 5, "name": "Coracao de Gelo Eterno", "role": "especifico",
     "element": "Gelo", "affinity": "Glacial",
     "lore": "Coracao de um urso que vive em geleiras ancestrais.",
     "effect": "Congela o ar ao redor num halo de nevoa.", "locais": "Geleiras milenares"},
    {"creature": "Quimera-Prismatica", "tier": 6, "name": "Essencia Prismatica", "role": "especifico",
     "element": "Energia", "affinity": "Arcano",
     "lore": "Cristal multicor formado no cerne de uma quimera lendaria.",
     "effect": "Refrata a luz em todas as cores e zumbe num tom grave.", "locais": "Confins, fendas planares"},

    # ===== Preenchimento da grade elemento x tier (partes especifico) — rotaciona criatura
    # (humilde no T1 -> epica no T6) e orgao (glandula/visceira/coracao/nucleo/essencia). =====
    # ---- Fogo (faltava T2,3,4,6) ----
    {"creature": "Cao-de-Brasa", "tier": 2, "name": "Presa Incandescente", "role": "especifico",
     "element": "Fogo", "affinity": "Igneo", "lore": "Presa de um cao de cavernas vulcanicas que guarda calor.",
     "effect": "Esquenta na mao e cheira a carvao.", "locais": "Cavernas vulcanicas"},
    {"creature": "Basilisco-Igneo", "tier": 3, "name": "Escama Ardente", "role": "especifico",
     "element": "Fogo", "affinity": "Igneo", "lore": "Escama de um reptil cujo bafo resseca a terra.",
     "effect": "Irradia um brilho ambar e morno.", "locais": "Campos de lava"},
    {"creature": "Drake-de-Lava", "tier": 4, "name": "Glandula Vulcanica", "role": "especifico",
     "element": "Fogo", "affinity": "Igneo", "lore": "Glandula de um drake que aninha em crateras ativas.",
     "effect": "Pulsa como brasa viva.", "locais": "Crateras ativas"},
    {"creature": "Dragao-Cinza", "tier": 6, "name": "Coracao Flamejante", "role": "especifico",
     "element": "Fogo", "affinity": "Igneo", "lore": "Coracao de um dragao anciao do fogo.",
     "effect": "Bate com um estrondo de forja.", "locais": "Calderas lendarias"},
    # ---- Gelo (faltava T2,3,4,6) ----
    {"creature": "Raposa-da-Neve", "tier": 2, "name": "Presa de Geada", "role": "especifico",
     "element": "Gelo", "affinity": "Glacial", "lore": "Presa de uma raposa que caca sob a neve.",
     "effect": "Fria, cobre-se de cristais.", "locais": "Tundras"},
    {"creature": "Alce-Invernal", "tier": 3, "name": "Glandula Glacial", "role": "especifico",
     "element": "Gelo", "affinity": "Glacial", "lore": "Glandula de um alce das tundras altas.",
     "effect": "Exala um vapor frio.", "locais": "Encostas nevadas"},
    {"creature": "Mamute-Gelado", "tier": 4, "name": "Nucleo Congelante", "role": "especifico",
     "element": "Gelo", "affinity": "Glacial", "lore": "Nucleo de um mamute preservado no gelo eterno.",
     "effect": "Congela a umidade ao redor.", "locais": "Geleiras"},
    {"creature": "Wyvern-do-Inverno", "tier": 6, "name": "Coracao de Inverno", "role": "especifico",
     "element": "Gelo", "affinity": "Glacial", "lore": "Coracao de uma wyvern das geleiras lendarias.",
     "effect": "Exala um frio que tira o folego.", "locais": "Picos eternos"},
    # ---- Eletrico (faltava T1,3,4,5,6) ----
    {"creature": "Pulga-Estatica", "tier": 1, "name": "Bolsa Estatica", "role": "especifico",
     "element": "Eletrico", "affinity": "Tempestade", "lore": "Saco de um inseto saltador que acumula estatica.",
     "effect": "Solta estalos azuis.", "locais": "Campos secos"},
    {"creature": "Enguia-Faiscante", "tier": 3, "name": "Orgao Eletrico", "role": "especifico",
     "element": "Eletrico", "affinity": "Tempestade", "lore": "Orgao de uma enguia de lagoas tempestuosas.",
     "effect": "Choca quem a toca.", "locais": "Lagoas"},
    {"creature": "Lince-Tempestade", "tier": 4, "name": "Glandula Voltaica", "role": "especifico",
     "element": "Eletrico", "affinity": "Tempestade", "lore": "Glandula de um felino que caca sob trovoadas.",
     "effect": "Os pelos eriçam por perto.", "locais": "Planaltos ventosos"},
    {"creature": "Roc-Eletrico", "tier": 5, "name": "Nucleo Faiscante", "role": "especifico",
     "element": "Eletrico", "affinity": "Tempestade", "lore": "Nucleo de uma ave gigante das nuvens carregadas.",
     "effect": "Crepita com arcos eletricos.", "locais": "Altas tempestades"},
    {"creature": "Dragao-Tempestade", "tier": 6, "name": "Essencia Voltaica", "role": "especifico",
     "element": "Eletrico", "affinity": "Tempestade", "lore": "Coracao eletrico de um dragao das tempestades.",
     "effect": "Zumbe com alta tensao.", "locais": "Olhos de tempestade"},
    # ---- Veneno (faltava T1,3,4,5,6) ----
    {"creature": "Aranha-de-Porao", "tier": 1, "name": "Saco de Peconha", "role": "especifico",
     "element": "Veneno", "affinity": "Toxico", "lore": "Saco venenoso de uma aranha comum de poroes.",
     "effect": "Goteja um liquido ambar.", "locais": "Poroes, grutas"},
    {"creature": "Naja-Sombria", "tier": 3, "name": "Presa Venenosa", "role": "especifico",
     "element": "Veneno", "affinity": "Toxico", "lore": "Presa de uma serpente de pantanos profundos.",
     "effect": "A ponta escorre veneno.", "locais": "Pantanos"},
    {"creature": "Escorpiao-Gigante", "tier": 4, "name": "Ferrao Toxico", "role": "especifico",
     "element": "Veneno", "affinity": "Toxico", "lore": "Ferrao de um escorpiao das dunas.",
     "effect": "Pulsa com veneno espesso.", "locais": "Dunas"},
    {"creature": "Hidra-Menor", "tier": 5, "name": "Bile Venenosa", "role": "especifico",
     "element": "Veneno", "affinity": "Toxico", "lore": "Bile de um reptil de muitas cabecas dos charcos.",
     "effect": "Borbulha um caldo esverdeado.", "locais": "Charcos profundos"},
    {"creature": "Wyrm-Venenoso", "tier": 6, "name": "Coracao Peconhento", "role": "especifico",
     "element": "Veneno", "affinity": "Toxico", "lore": "Coracao de um wyrm dos pantanos lendarios.",
     "effect": "Exala um bafo toxico.", "locais": "Pantanos ancestrais"},
    # ---- Acido (faltava T1,3,4,5,6) ----
    {"creature": "Caracol-Acido", "tier": 1, "name": "Muco Corrosivo", "role": "especifico",
     "element": "Acido", "affinity": "Corrosivo", "lore": "Muco de um caracol que dissolve folhas.",
     "effect": "Espuma e corroi devagar.", "locais": "Florestas umidas"},
    {"creature": "Verme-Dissolvente", "tier": 3, "name": "Glandula Acida", "role": "especifico",
     "element": "Acido", "affinity": "Corrosivo", "lore": "Glandula de um verme que escava pela rocha.",
     "effect": "Fumega ao contato.", "locais": "Tuneis"},
    {"creature": "Reptil-Cuspidor", "tier": 4, "name": "Bolsa Acida", "role": "especifico",
     "element": "Acido", "affinity": "Corrosivo", "lore": "Bolsa de um reptil que cospe acido.",
     "effect": "Cheira a metal queimado.", "locais": "Desfiladeiros"},
    {"creature": "Limo-Ancestral", "tier": 5, "name": "Nucleo Corrosivo", "role": "especifico",
     "element": "Acido", "affinity": "Corrosivo", "lore": "Nucleo de uma gosma viva das profundezas.",
     "effect": "Derrete o que toca.", "locais": "Abismos"},
    {"creature": "Dragao-Acido", "tier": 6, "name": "Essencia Corrosiva", "role": "especifico",
     "element": "Acido", "affinity": "Corrosivo", "lore": "Glandula de um dragao corrosivo lendario.",
     "effect": "Evapora num acido brilhante.", "locais": "Fossas venenosas"},
    # ---- Necrotico (faltava T1,2,4,5,6) ----
    {"creature": "Rato-Pestilento", "tier": 1, "name": "Vesicula Putrida", "role": "especifico",
     "element": "Necrotico", "affinity": "Funebre", "lore": "Vesicula de um rato de criptas.",
     "effect": "Cheira a podridao.", "locais": "Criptas"},
    {"creature": "Morcego-Sombrio", "tier": 2, "name": "Glandula Necrotica", "role": "especifico",
     "element": "Necrotico", "affinity": "Funebre", "lore": "Glandula de um morcego que se alimenta de carnica.",
     "effect": "Fria como um tumulo.", "locais": "Cavernas funebres"},
    {"creature": "Carcaca-Animada", "tier": 4, "name": "Medula Necrosada", "role": "especifico",
     "element": "Necrotico", "affinity": "Funebre", "lore": "Medula de um resto que se recusa a morrer.",
     "effect": "Pulsa com um frio morbido.", "locais": "Campos de batalha"},
    {"creature": "Carnical-Antigo", "tier": 5, "name": "Coracao Apodrecido", "role": "especifico",
     "element": "Necrotico", "affinity": "Funebre", "lore": "Coracao de um devorador de mortos ancestral.",
     "effect": "Bate devagar, gelado.", "locais": "Necropoles"},
    {"creature": "Lich-Bestial", "tier": 6, "name": "Essencia Necrotica", "role": "especifico",
     "element": "Necrotico", "affinity": "Funebre", "lore": "Nucleo de uma fera morta-viva lendaria.",
     "effect": "Suga a luz ao redor.", "locais": "Tumbas lendarias"},
    # ---- Radiante (faltava T1,2,4,5,6) ----
    {"creature": "Pirilampo-Aureo", "tier": 1, "name": "Bolsa Luminosa", "role": "especifico",
     "element": "Radiante", "affinity": "Celeste", "lore": "Bolsa de luz de um vaga-lume das clareiras.",
     "effect": "Brilha suave no escuro.", "locais": "Clareiras"},
    {"creature": "Coruja-Solar", "tier": 2, "name": "Glandula Solar", "role": "especifico",
     "element": "Radiante", "affinity": "Celeste", "lore": "Glandula de uma coruja que caca ao amanhecer.",
     "effect": "Emite um brilho dourado.", "locais": "Bosques altos"},
    {"creature": "Pegaso-Luminoso", "tier": 4, "name": "Nucleo Radiante", "role": "especifico",
     "element": "Radiante", "affinity": "Celeste", "lore": "Nucleo de um equino alado da aurora.",
     "effect": "Reluz como o sol nascente.", "locais": "Picos sagrados"},
    {"creature": "Leao-Solar", "tier": 5, "name": "Coracao Radiante", "role": "especifico",
     "element": "Radiante", "affinity": "Celeste", "lore": "Coracao de um felino sagrado dos planaltos.",
     "effect": "Aquece e ilumina.", "locais": "Planaltos ensolarados"},
    {"creature": "Fenix", "tier": 6, "name": "Essencia Radiante", "role": "especifico",
     "element": "Radiante", "affinity": "Celeste", "lore": "Nucleo flamejante de uma fenix lendaria.",
     "effect": "Pulsa com luz que cega.", "locais": "Ninhos de fogo sagrado"},
    # ---- Psiquico (faltava T1,2,4,5,6) ----
    {"creature": "Traca-Onirica", "tier": 1, "name": "Ganglio Palido", "role": "especifico",
     "element": "Psiquico", "affinity": "Onirico", "lore": "Ganglio de um inseto que se alimenta de sonhos.",
     "effect": "Provoca leve sonolencia.", "locais": "Forros e poroes"},
    {"creature": "Polvo-Anil", "tier": 2, "name": "Saco Psiquico", "role": "especifico",
     "element": "Psiquico", "affinity": "Onirico", "lore": "Saco neural de um cefalopode de aguas calmas.",
     "effect": "Sussurra na mente.", "locais": "Aguas calmas"},
    {"creature": "Mente-Flutuante", "tier": 4, "name": "Nucleo Psiquico", "role": "especifico",
     "element": "Psiquico", "affinity": "Onirico", "lore": "Nucleo de uma aberracao que paira em cavernas.",
     "effect": "Distorce os pensamentos por perto.", "locais": "Cavernas fundas"},
    {"creature": "Esfinge-Menor", "tier": 5, "name": "Glandula Onirica", "role": "especifico",
     "element": "Psiquico", "affinity": "Onirico", "lore": "Glandula de uma guardia de enigmas.",
     "effect": "Induz visoes fugazes.", "locais": "Ruinas no deserto"},
    {"creature": "Devorador-de-Mentes", "tier": 6, "name": "Essencia Psiquica", "role": "especifico",
     "element": "Psiquico", "affinity": "Onirico", "lore": "Nucleo de um aberrante lendario.",
     "effect": "Zumbe com vozes alheias.", "locais": "Subterraneos profundos"},
    # ---- Trovao (faltava T1,2,3,5,6) ----
    {"creature": "Grilo-Estrondo", "tier": 1, "name": "Membrana Sonora", "role": "especifico",
     "element": "Trovao", "affinity": "Ressonante", "lore": "Membrana de um inseto que estridula alto.",
     "effect": "Estala como um tiro seco.", "locais": "Campos"},
    {"creature": "Sapo-Tambor", "tier": 2, "name": "Saco Ressonante", "role": "especifico",
     "element": "Trovao", "affinity": "Ressonante", "lore": "Saco vocal de um anfibio de gargantas profundas.",
     "effect": "Ressoa um grave ao apertar.", "locais": "Cavernas umidas"},
    {"creature": "Bisao-Trovejante", "tier": 3, "name": "Chifre Ressonante", "role": "especifico",
     "element": "Trovao", "affinity": "Ressonante", "lore": "Chifre de um bisao das planicies de tempestade.",
     "effect": "Vibra com um estrondo abafado.", "locais": "Planicies"},
    {"creature": "Elefante-Trovao", "tier": 5, "name": "Nucleo Trovejante", "role": "especifico",
     "element": "Trovao", "affinity": "Ressonante", "lore": "Nucleo de um paquiderme cujo passo troveja.",
     "effect": "Estronda ao menor toque.", "locais": "Savanas"},
    {"creature": "Behemoth-Sonoro", "tier": 6, "name": "Essencia Trovejante", "role": "especifico",
     "element": "Trovao", "affinity": "Ressonante", "lore": "Coracao de um colosso do trovao.",
     "effect": "Ribomba como uma avalanche.", "locais": "Vales lendarios"},
    # ---- Energia (faltava T1,2,3,5) ----
    {"creature": "Mariposa-Arcana", "tier": 1, "name": "Bolsa Eterea", "role": "especifico",
     "element": "Energia", "affinity": "Arcano", "lore": "Bolsa de po de uma mariposa atraida por mana.",
     "effect": "Cintila com um po azulado.", "locais": "Fontes de mana"},
    {"creature": "Gato-Espectral", "tier": 2, "name": "Glandula Arcana", "role": "especifico",
     "element": "Energia", "affinity": "Arcano", "lore": "Glandula de um felino meio-etereo.",
     "effect": "Some e reaparece com um brilho.", "locais": "Locais encantados"},
    {"creature": "Corvo-Etereo", "tier": 3, "name": "Coracao Arcano", "role": "especifico",
     "element": "Energia", "affinity": "Arcano", "lore": "Coracao de uma ave que voa entre planos.",
     "effect": "Vibra com energia bruta.", "locais": "Fendas planares"},
    {"creature": "Quimera-Menor", "tier": 5, "name": "Nucleo Arcano", "role": "especifico",
     "element": "Energia", "affinity": "Arcano", "lore": "Nucleo de uma fera de mana instavel.",
     "effect": "Pulsa em cores cambiantes.", "locais": "Zonas de mana selvagem"},
]

# Escala de 5 tiers (sem comum/lendario): descarta as criaturas de T6 (a escada perdeu o topo).
CREATURE_MATERIALS = [c for c in CREATURE_MATERIALS if c["tier"] <= 5]


def write_doc(path=None):
    """Gera um .md legivel dos espolios de caca (espelha generated_materials.write_doc)."""
    import os
    if path is None:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "espolios_caca.md")
    lines = ["# Espolios de Caca (Cacador)", "",
             "Criaturas inventadas (alta fantasia). O Cacador escolhe a criatura e colhe em "
             "quantidade. _Gerado de `seed/creature_materials.py`._", "",
             "| Criatura | Material | Papel | Elemento | Tier | Lore | Efeito |",
             "|---|---|---|---|---|---|---|"]
    for m in sorted(CREATURE_MATERIALS, key=lambda x: (x["tier"], x["name"])):
        lines.append(f"| {m['creature']} | {m['name']} | {m['role']} | {m['element']} "
                     f"| {m['tier']} | {m['lore']} | {m['effect']} |")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path
