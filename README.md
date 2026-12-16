# Stratégie de Trading XAUUSD 15 Minutes

Stratégie de suivi de tendance sur l'or (XAUUSD) en time frame 15 minutes,
fournie avec :

- un moteur de backtest en **Python pur** (aucune dépendance à installer),
- une **stratégie Pine Script v5 pour TradingView**,
- un **Expert Advisor MetaTrader 5** (MQL5) qui applique la même logique en direct,
- une configuration centralisée dans `config.json`.

## Logique de la stratégie

**Indicateurs**

| Indicateur | Réglage | Rôle |
|---|---|---|
| EMA rapide | 20 | Direction de court terme |
| EMA lente | 50 | Direction de fond |
| RSI | 14 | Filtre de momentum |
| ATR | 14 | Dimensionnement du stop et de l'objectif |

**Signaux**

- **Achat** : EMA 20 > EMA 50, clôture au-dessus de l'EMA 20, et RSI entre 50 et 70.
- **Vente** : EMA 20 < EMA 50, clôture sous l'EMA 20, et RSI entre 30 et 50.
- Les signaux sont évalués **à la clôture** de la bougie de 15 minutes ; l'entrée
  se fait à l'ouverture de la bougie suivante.

**Gestion du risque**

- Stop loss : **1,5 × ATR** depuis le prix d'entrée.
- Take profit : **2,25 × ATR** (ratio risque/rendement de 1:1,5).
- Taille de position calculée pour risquer **1 % du capital** par trade.
- Sessions de trading : **07h00 → 20h00 UTC** (Londres + New York), pour éviter
  les spreads élevés d'Asie et le rollover.
- Une seule position à la fois ; position close en fin de session si ni le SL
  ni le TP n'a été touché.

## Capital de départ : 1000 €

Les scripts sont calibrés pour un capital initial de **1000 €**.

**Ce que ça implique sur XAUUSD** (1 lot = 100 oz ; lot minimum 0,01 = 1 oz,
soit 1 $ de gain ou perte par dollar de mouvement) :

- Risque visé : **1 % = ~10 $ par trade**.
- En 15 minutes, l'ATR fait typiquement 3 à 8 $, donc un stop à 1,5 × ATR
  fait 5 à 12 $ de distance → avec 0,01 lot, le risque réel par trade est de
  **0,5 à 1,5 %** : c'est viable et cohérent avec la gestion à 1 %.
- La taille est calculée automatiquement dans les scripts, avec plafond au
  lot minimum 0,01 : ne forcez jamais un lot supérieur « pour gagner plus
  vite » — c'est le risque qui explose, pas le rendement.
- Avec le temps, quand le capital grandit, les scripts augmentent seuls la
  taille (risque toujours en % de l'équité) : c'est l'effet cumulé voulu.

**Attentes réalistes** : à 1 % de risque et un facteur de profit de 1,5,
l'espérance est de l'ordre de **+3 à +8 % par mois** sur un bon mois, avec
des semaines négatives normales. Quiconque promet de transformer 1000 € en
10 000 € en un mois ment : la régularité bat la vitesse.

## Utilisation du backtest

1. Exportez l'historique XAUUSD M15 en CSV (depuis MT5 : *Outils → Centre de
   données*, ou depuis TradingView) avec les colonnes
   `time,open,high,low,close,volume`, l'heure en UTC.
2. Placez le fichier dans `data/XAUUSD_15m.csv` (ou ajustez `data_csv` dans
   `config.json`).
3. Lancez :

```bash
cd strategy
python3 backtest.py
```

Le script affiche les statistiques (rendement, taux de réussite, profit
factor, drawdown maximal) et écrit le détail des trades dans
`backtest_trades.csv`.

## Guide rapide 5 minutes / 15 minutes

Les scripts TradingView fonctionnent sur **tout time frame** : le graphique
détermine l'unité de temps, les indicateurs s'adaptent seuls. Le filtre de
volatilité est automatique (ATR actuel comparé à sa propre moyenne), donc
aucun réglage à changer en passant du 5m au 15m.

**Réglages conseillés**

| Paramètre | 15 minutes | 5 minutes |
|---|---|---|
| Mode (script combiné) | C : Combiné | B : Supertrend/ADX |
| Force des swings (Wyckoff) | 5 | 7 |
| ADX minimum | 20 | 25 (plus strict : plus de bruit en 5m) |
| Stop Loss | 1,5 × ATR | 1,5 × ATR |
| Take Profit | 2,25 × ATR (ou R = 2) | 2 × ATR (ou R = 2) |
| Risque par trade | 1 % | 0,5–1 % (plus de signaux = plus de série de pertes) |
| Session | 07h–20h UTC | 07h–20h UTC, éviter 16h30 (ouvertures US) |

**Pourquoi ces différences** : le 5 minutes génère beaucoup plus de signaux et
beaucoup plus de faux signaux — le filtre ADX/Supertrend plus strict
compense. Le 15 minutes est plus lisible, c'est le meilleur point de départ.

**Méthode de validation (à faire une fois, dans l'ordre)**

1. Graphique XAUUSD 15m, historique **1 an ou plus** → notez le facteur de
   profit de chaque mode du script combiné et du script Wyckoff.
2. Gardez le meilleur, activez une commission (~7 USD/lot) dans Propriétés :
   le facteur doit rester ≥ 1,5.
3. Changez la période affichée (6 derniers mois seulement) : la stratégie
   doit rester positive sur des données qu'elle n'a pas « vues ».
4. Répétez en 5 minutes avec les réglages du tableau.
5. Compte démo 2 à 4 semaines avant le réel.

## Script maître : les 5 modes en un seul fichier

`tradingview/XAUUSD_Master.pine` réunit **toutes** les approches dans un seul
script, avec un sélecteur de mode :

| Mode | Logique | Type |
|---|---|---|
| A : EMA/RSI | EMA 20/50 + RSI + EMA 200 | Continuation |
| B : Supertrend/ADX | Supertrend (3, 10) + ADX ≥ 20 | Continuation |
| C : Combiné A+B | A **et** B doivent confirmer | Double filtre |
| D : Wyckoff (sweep) | Spring/Upthrust + FVG + EMA 200 | Retournement |
| **E : Tout combiné** | Sweep Wyckoff **dans le sens** de la tendance EMA | Hybride |

Le mode E est la vraie combinaison des deux familles : le balayage de
liquidité sert de **déclencheur d'entrée**, la structure EMA sert de **filtre
de contexte** (achat du spring seulement quand EMA 20 > EMA 50 et prix au-dessus
de l'EMA 200). Les modes D/E utilisent un stop sous le creux du sweep et un
take profit sur la liquidité opposée ou en multiple de risque.

## Approche SMC / ICT + Wyckoff

`tradingview/XAUUSD_SMC_Wyckoff15.pine` implémente une logique différente :
le trading des **retournements en phase C de Wyckoff** via les balayages de
liquidité (concepts ICT/SMC) :

- **Structure** : les swing lows/highs récents (pivots) forment les poches de
  liquidité de part et d'autre de la consolidation (phases A/B de Wyckoff).
- **Signal d'achat (Spring)** : le prix perce le swing low puis **reclose
  au-dessus** (balayage/stop hunt) — confirmation optionnelle par un FVG
  haussier récent et le contexte EMA 200.
- **Signal de vente (Upthrust)** : l'inverse sur le swing high.
- **Stop** : sous le creux du sweep (buffer ATR réglable).
- **Take profit** : la liquidité opposée du range (haut du range pour un
  spring), ou un multiple de risque (R par défaut = 2).
- Break-even à 1 R, sessions 07h–20h UTC, risque 1 % du capital.

## Utilisation sur TradingView

1. Ouvrez le **Pine Editor** sur un graphique **XAUUSD en 15 minutes**.
2. Copiez le contenu de `tradingview/XAUUSD_Trend15.pine` dans l'éditeur.
3. Cliquez sur **Ajouter au graphique** ; la stratégie s'affiche avec ses
   signaux, les EMAs et le fond grisé hors session.
4. Réglez les paramètres dans l'onglet du script (EMAs, RSI, ATR, risque,
   session). La session par défaut est 07h00–20h00 UTC.
5. Les résultats (trades, win rate, drawdown) apparaissent dans l'onglet
   **Strategy Tester**. Activez éventuellement une commission/spread dans les
   propriétés pour des résultats réalistes.

## Utilisation de l'EA MetaTrader 5

1. Copiez `mql5/XAUUSD_Trend15_EA.mq5` dans `MQL5/Experts/`.
2. Compilez dans MetaEditor (F7).
3. Attachez l'EA à un graphique **XAUUSD M15**.
4. Testez d'abord en **compte démo** et validez avec le Strategy Tester de MT5
   sur plusieurs années de données avant tout passage en réel.

## Avertissement important

Aucune stratégie de trading n'est garantie rentable. Ce dépôt fournit un cadre
et un exemple à tester, optimiser et valider soi-même sur vos propres données :
les marchés changent, le sur-ajustement existe, et les résultats passés ne
préjugent jamais des résultats futurs. Ne tradez que de l'argent que vous
pouvez vous permettre de perdre.

## Structure du dépôt

```
xauusd-15m-strategy/
├── config.json              # Paramètres de la stratégie
├── strategy/
│   ├── indicators.py        # EMA, RSI, ATR et génération des signaux
│   └── backtest.py          # Moteur de backtest (Python pur)
├── mql5/
│   └── XAUUSD_Trend15_EA.mq5  # EA MetaTrader 5 équivalent
├── tradingview/
│   └── XAUUSD_Trend15.pine    # Stratégie Pine Script v5 pour TradingView
└── data/
    └── (placez ici votre CSV XAUUSD M15)
```
