# PROJECT MOO // BLOOMBERG BOVINE QUANT DESK
### Institutional Multi-Factor Quantitative Trading System for Cattle Markets
**100% Free & Open-Source Commodity Quantitative Platform — v2.2**

---

## 1. Executive Overview

**Project MOO (ALPHA-BOVINE)** is an institutional-grade, multi-factor algorithmic trading and risk platform engineered specifically for bovine livestock commodities. The platform models the physical and financial microeconomics of the North American beef supply chain—from cow-calf breeding herds and stocker backgrounding to feedlot conversion margins, packer slaughter dynamics, and wholesale distribution—without requiring paid API licenses or terminal subscriptions.

```
                    +-------------------------------------------------------------+
                    |                   100% FREE DATA PIPELINE                   |
                    |  * Yahoo Finance Continuous Futures (LE=F, GF=F, ZC=F,      |
                    |    ZM=F, HE=F, DC=F, CL=F, DX-Y.NYB)                        |
                    |  * CFTC Commitments of Traders (COT Public Archives)        |
                    |  * FRED Macroeconomic Series (Beef CPI, Real Yields, DXY)   |
                    |  * US Drought Monitor (Plains Pasture Severity Index)       |
                    |  * NOAA CPC ONI (Equatorial Pacific SST Anomaly Archives)   |
                    +------------------------------+------------------------------+
                                                   |
                                                   v
                    +-------------------------------------------------------------+
                    |            MULTI-FACTOR ALPHA ENGINE v2.0                   |
                    |  [1] Cattle Crush & Feedlot Economics (Margin $/head & cwt) |
                    |  [2] CFTC COT Smart Money Sentiment (Commercial Index)      |
                    |  [3] Biological Bovine Seasonality & Grilling Cycles        |
                    |  [4] US Drought Severity, ENSO Climatology & DXY Elasticity |
                    |  [5] Kalman + MACD + Bollinger Squeeze + CMO (v2.0 ★)      |
                    |  [6] Cross-Asset Corn Velocity Leading Indicator (v2.0 NEW) |
                    |  [7] Stacked Ensemble ML: HistGB + RF + ET + Meta-LR (v2.0) |
                    +------------------------------+------------------------------+
                                                   |
                                                   v
                    +-------------------------------------------------------------+
                    |            INSTITUTIONAL RISK & EXECUTION ENGINE            |
                    |  * Volatility-Targeted Position Sizing (15% Target Vol)     |
                    |  * CME Contract Multipliers ($400/pt Live, $500/pt Feeder)  |
                    |  * Dynamic ATR Stop Loss & Chandelier Trailing Take Profit  |
                    |  * Climatology Buffers (2.8x ATR in Super El Nino Regimes)  |
                    |  * Portfolio Drawdown Circuit Breakers (Soft: 8%, Hard: 15%)|
                    |  * Half-Kelly Position Sizing Hints (v2.0 NEW)             |
                    +------------------------------+------------------------------+
                                                   |
                                                   v
                    +-------------------------------------------------------------+
                    |                INTERFACES & EXECUTION MODES                 |
                    |  * Bloomberg Terminal Web Cockpit (6 Workstations)          |
                    |    - 01 // LIVE COCKPIT (8-Asset Quotes, 7-Factor Radar)    |
                    |    - 02 // STRATEGY BACKTESTER (Portfolio, IC & Kelly)      |
                    |    - 03 // FACTOR RESEARCH (8 Panes: Crush..ML..Options/LRP) |
                    |    - 04 // PAPER PORTFOLIO (Accounting & Position Brackets) |
                    |    - 05 // CME SPECS & FREE DATA ARCHITECTURE               |
                    |    - 06 // GLOBAL SUPPLY CHAIN, AIS FLEET & INDUSTRY COSTS  |
                    |  * Automated CLI Scanner & Event-Driven Backtester          |
                    |  * Persistent Simulated Paper Trading & Audit Journal       |
                    +-------------------------------------------------------------+
```

---

## 2. Core Quantitative Factors (v2.0)

### 1. Cattle Crush Spread & Feedlot Economics Margin Factor
Models the transformation economics of the commercial feeding sector:
$$\text{Gross Feedlot Margin } (\$/\text{head}) = 13.0 \times P_{\text{Live}} - \left(7.5 \times P_{\text{Feeder}} + 50.0 \times \frac{P_{\text{Corn}}}{100}\right) - \$85.00\text{ Yardage}$$
* **Negative Margin Z-Score ($Z < -1.5$):** Feedlots incur acute operational losses → cut back calf placements → induces a medium-term slaughter deficit → **Bullish Live Cattle / Bearish Feeder Cattle**.
* **Elevated Margin Z-Score ($Z > +1.5$):** Feedlot windfall margins trigger aggressive placements → future fed supply surplus → **Bearish Live Cattle**.
* **Feeder-to-Live Price Ratio ($P_{\text{Feeder}} / P_{\text{Live}}$):** Statistical arbitrage spread trading centered at the $1.35$ equilibrium parity (shifts to $1.42$ under Super El Nino regimes).

### 2. CFTC Commitments of Traders (COT) Smart Money Factor
* **Commercial Hedgers (Smart Money):** Cattle ranchers, feedlot operators, and meat packers. Evaluated using a 3-year rolling percentile index:
  $$\text{COT Index}_t = \frac{\text{CommNet}_t - \min_{756}(\text{CommNet})}{\max_{756}(\text{CommNet}) - \min_{756}(\text{CommNet})} \times 100$$
  * $\text{COT Index} > 80$: Commercial accumulation → cyclical bottom signal.
  * $\text{COT Index} < 20$: Commercial distribution / Speculator bubble → exhaustion top warning.
* **Managed Money Crowding:** Measures one-sided CTA and trend-following speculator crowding susceptible to liquidity cascades.

### 3. Biological Seasonality & Climatology Factor
* **Spring Grilling Season (March-May):** Peak packer procurement ahead of Memorial Day and Fourth of July wholesale retail demand (+0.70 normalized score).
* **Autumn Calf Run (September-November):** Spring-born calves are weaned off pasture and auctioned into feedlots, producing a seasonal supply flush in feeder cattle (-0.60 score in normal years; suppressed to $+0.15$ during Super El Nino).
* **Winter Storm Lag (December-February):** Subtropical blizzards and feedlot mud decrease Average Daily Gain (ADG), causing slaughter delays and prompt tightness (+0.25 score; amplified under El Nino).

### 4. US Drought Severity, ENSO Climatology & Macro Factor
* **Oceanic Nino Index (ONI):** Measures equatorial Pacific Sea Surface Temperature (SST) anomalies in the Nino 3.4 region:
  * $\text{ONI} \ge +2.0^\circ\text{C}$ (Super El Nino): Southern Plains pasture hydration induces aggressive heifer retention, creating an acute prompt slaughter shortage ($\text{Alpha: } +0.35$).
  * $\text{ONI} \le -0.5^\circ\text{C}$ (La Nina): Severe plains drought forces distress cow herd liquidation.
* **Plains Pasture Drought Severity:** 180-day rolling NDMC pasture stress index relative to the 35.0 baseline.
* **US Dollar Index (DXY) Elasticity:** Dollar weakness expands purchasing power for US beef exports across Asian and Latin American markets.
* **Protein Substitution Ratio:** Models mean-reverting equilibrium between Live Cattle and Lean Hogs ($P_{\text{LE}} / P_{\text{HE}}$).

### 5. Quantitative Technical & Trend Momentum (v2.0 ★ Enhanced)
* **1D Adaptive Kalman Filter:** Zero-lag linear state estimation filter tracking underlying trend velocity without phase distortion.
* **Donchian 20-Day Channels & ATR Volatility Breakout:** Captures institutional breakout momentum.
* **Garman-Klass Volatility Estimator:** Extreme-value OHLC variance metric offering ~8x statistical efficiency over standard close-to-close estimators for dynamic risk scaling.
* **MACD Histogram Signal (v2.0 NEW):** 12/26/9 MACD histogram normalized by 60-day rolling standard deviation. Provides early confirmation of momentum regime changes independent of raw price levels.
* **Bollinger Band Squeeze Detector (v2.0 NEW):** Detects compression of Bollinger Bands inside Keltner Channels as a pre-breakout signal. Directional bias from close vs midband determines bullish vs bearish squeeze orientation.
* **Chande Momentum Oscillator (v2.0 NEW):** Measures raw momentum as the ratio of up-period sum vs down-period sum over a 14-day window, providing an oscillator orthogonal to RSI.

### 6. Cross-Asset Corn Velocity Leading Indicator (v2.0 NEW)
* Corn futures price momentum (20d + 60d blend) is used as a **leading indicator** for feedlot margin expansion. Falling corn prices (negative momentum) signal expanding feedlot margins 3–6 months forward, creating a bullish primary signal for Live Cattle and Feeder Cattle.
* Under Super El Niño regimes (bumper corn crop), this factor receives an elevated weight of $10\%$ (up from baseline $7\%$) due to its increased predictive power during grain supply surges.

### 7. Walk-Forward Stacked Ensemble Machine Learning Alpha (v2.0 ★ Enhanced)
* **v2.0 Three-Layer Ensemble Architecture:**
  * **Level-0 Base Learners:** HistGradientBoostingClassifier + RandomForestClassifier + ExtraTreesClassifier (decorrelated tree ensemble for lower variance).
  * **Level-1 Meta-Learner:** LogisticRegression trained on out-of-fold stacking predictions from Level-0 for optimal blending.
  * **Dynamic Accuracy Weighting:** Each base learner's weight is proportional to its rolling OOS accuracy on the most recent validation fold.
* **Expanded Feature Set (v2.0):** Adds MACD histogram, Bollinger %B, volatility regime ratio, factor z-scores, factor cross-momentum (5d + 20d deltas), cross-factor interactions (Crush × Macro, Technical × COT), cyclical month encoding (sin/cos), and volume-weighted return.
* **Tanh Signal Calibration (v2.0):** Probability-to-signal conversion now uses `tanh` for smoother curvature vs linear clipping, improving signal continuity and reducing extreme threshold artifacts.
* **Strict Walk-Forward Cross-Validation:** Expanding window retraining with a 5-day forward embargo buffer to eliminate data leakage and lookahead contamination.

---

## 3. Super El Nino Climatology Compensation Engine

An intense ENSO warm phase (Super El Nino, $\text{ONI} \ge +2.0^\circ\text{C}$) fundamentally alters livestock microeconomics:

```
                  +-------------------------------------------------------------+
                  |              ACTIVE SUPER EL NINO REGIME (+2.30 C)          |
                  +------------------------------+------------------------------+
                                                 |
         +-----------------------+---------------+-----------------------+
         |                       |                                       |
         v                       v                                       v
[ Southern Plains Moisture ] [ Midwest Corn Bumper Crop ] [ Subtropical Mud & Storms ]
  * Breaks multi-year drought   * Low feed grain costs (ZC=F)   * Winter feedlot mud drag
  * Lush winter wheat pasture   * Expands Feedlot Margins       * Cuts Daily Gain (ADG) -12%
  * Ranchers retain heifers     * Feedlots bid up calves        * Delays slaughter delivery
         |                       |                                       |
         v                       v                                       v
[ Structural Beef Deficit ]  [ Feeder Parity Expands ]      [ Winter Prompt Tightness ]
  * Acute slaughter shortfall  * Parity target: 1.35 -> 1.42  * December-February rally
  * Multi-year secular bull    * Feeder calf price premium    * Widens ATR stop buffers
```

### Compensation Parameters
1. **Regime Factor Allocation (`SUPER_ELNINO_FACTOR_WEIGHTS`):**
   * Macro/Climatology weight increases to $0.22$, Corn Velocity increases to $0.10$ (maximum in this regime), and Technical Trend weight scales down to $0.10$ to prevent trend-following whipsaws.
2. **Seasonal Curve Modulation:**
   * **Autumn Calf Run Suppression:** Abundant winter wheat grazing allows ranchers to withhold calves from auction, neutralizing the autumn feeder price dip ($GF$ seasonal bias shifts from $-0.40$ to $+0.15$).
   * **Feedlot Mud Overhead:** Adds $+\$12/\text{head}$ in yardage overhead for muddy pen conditions.
   * **Feeder/Live Parity Equilibrium:** Shifts normal parity target from $1.35$ to $1.42$.
3. **Adaptive Risk Bounds:**
   * Expands stop-loss distance from $2.5 \times \text{ATR}$ to $2.8 \times \text{ATR}$ to prevent false liquidations during weather-driven headline volatility.

---

## 4. v2.0 – v2.2 Model & Terminal Enhancements Summary

| Component | v1.0 | v2.0 – v2.2 Enhancement |
| :--- | :--- | :--- |
| **ML Ensemble** | HistGB + RF | HistGB + RF + ExtraTreesClassifier + LogisticRegression meta-learner stacking |
| **ML Signal Conversion** | Linear clip `(p - 0.5) / 0.25` | Tanh-based smooth calibration `tanh(raw * 0.9)` |
| **ML Features** | 25–30 features | 40–55 features: MACD, Bollinger %B, vol regime, factor z-scores, cross-interactions |
| **ML Dynamic Weighting** | Fixed 60/40 blend | Accuracy-weighted per-fold ensemble blending |
| **Technical Factors** | Kalman + Donchian + RSI + Momentum | + MACD Histogram + Bollinger Squeeze + Chande CMO |
| **Factor Count** | 6 total (5 base + ML) | 7 total (6 base incl. Corn Velocity + Stacked ML Ensemble) |
| **Signal Smoothing** | Hard min-hold hysteresis | EMA-based exponential decay smoothing |
| **Alpha Filter** | None | Alpha momentum filter: suppresses counter-trend entries |
| **Position Sizing** | Volatility targeting only | + Half-Kelly fraction as sizing hint (surfaced in CLI & `OMON <GO>`) |
| **Factor Weighting** | Static | Optional rolling IC-weighted dynamic re-weighting (`use_ic_weighting`) |
| **Vol Regime Conditioning** | None | Vol regime dampener scales all factors 0.5–1.0× during spikes |
| **Spread Trading** | Z-score only | + Corn velocity confirmation for directional entry |
| **Dashboard Telemetry (v2.1)** | 5 Research Tabs | 7-factor radar, Kelly/IC backtest plots (`KELLY <GO>`, `IC <GO>`), 7 Research Tabs |
| **Live Public Data (v2.2)** | Synthetic Drought / Static KPIs | Live USDM Drought API, NOAA PSL ONI parser, USDA AMS Boxed Beef & FRED CPI with parquet fallback |
| **Portfolio Backtester (v2.2)** | Single-symbol only | Multi-asset `run_portfolio_backtest()` (`LE+GF+ZC+HE`), bi-monthly CME roll friction, Kelly sizing toggle & HTML/CSV exports |
| **ML Ops & Calibration (v2.2)** | In-memory only | `joblib`/pickle artifact persistence, OOS ROC-AUC/Brier reliability curve & horizon sensitivity sweeps |
| **Hedging & Supply Alpha (v2.2)** | Futures only | Black-76 futures options pricer, USDA LRP floor & collar payoff engine (`[08]`), supply-chain alpha conditioning |
| **Execution & Alerts (v2.2)** | Static keys / JSON only | Interactive `CMD>` terminal & quick-jump keys, `BovineAlertEngine` webhooks, margin utilization & `IBKRExecutionAdapter` |

---

## 5. Institutional Bloomberg Terminal Interface

The Streamlit web interface (`ui/app.py`) adheres strictly to Bloomberg Terminal design conventions:
* **Terminal Palette:** Obsidian black canvas (`#000000`), signature Bloomberg amber headers (`#ff9900`), terminal uptick green (`#00ff66`), crimson red (`#ff3b30`), cyan ratios (`#00e5ff`), and monospace typography (`Roboto Mono`).
* **Command Bar & Status Strip:** Top-level terminal emulation (`CMD> AGRI LE <GO>`), live connection status (`GLOBEX CME: LIVE`), UTC timestamps, and direct shortcut keys (`[F1: HELP]` through `[F12: VaR]`).
* **Universal Multi-Display & Mobile Responsive Engine:** Custom CSS Grid and `clamp(...)` fluid typography automatically scale from 4K/ultrawide displays (`max-width: 2200px`) down to tablets and smartphones (`< 360px` to `767px`) with full-width chart stacking, bottom-anchored Plotly legends, and touch-inertia scrolling.

### Home Cockpit Charts & Telemetry (`01 // LIVE COCKPIT`)
1. **Direct Terminal Keys & Status Bar**:
   * Direct shortcut navigation keys: `[F1: HELP]`, `[F2: BQ]`, `[F3: CRUSH]`, `[F4: CORR]`, `[F5: RADAR]`, `[F6: VOL]`, `[F7: COT]`, `[F8: REBAL]`, `[F9: DOM]`, `[F10: COF]`, `[F11: CUTOUT]`, `[F12: VaR]`.
   * Real-time network telemetry: Globex feed latency (1.2ms), CME ClearPort sync status, and automated risk circuit breaker status.
2. **Global Multi-Commodity Quote Board (`BQ <GO>`)**: Real-time quotes across the 8-asset commodity universe.
3. **Macro Climatology & USDA Fundamental Telemetry Strip (`AGRI DES <GO>`)**: 8 KPI cards with ENSO ONI, Drought, Feedlot Placements, Beef Cow Inventory, Cutout, Packer Margin, and DXY.
4. **Multi-Horizon Technical Trend Matrix (`TREND <GO>`)**: Multi-timeframe trend decomposition.
5. **Charts 1-12:** Full OHLC + Kalman, Crush Margin, Correlation Heatmap, 7-Factor Polar Radar (`ANR <GO>`), Term Structure, Vol Cone, COF, Cutout, COT, Protein Ratio, Depth of Market, and VaR Distribution.
6. **Execution Dispatch, Blotter & News Wire:** `OMON <GO>` (with Half-Kelly sizing edge), `BLOT <GO>`, and `NEWS <GO>`.

### Additional Dedicated Workstations
* **`02 // STRATEGY BACKTESTER`**: Interactive event-driven single-asset and multi-asset portfolio (`LE+GF+ZC+HE`) futures backtesting engine with point multipliers, tick slippage, bi-monthly CME roll friction, dynamic ATR stops, Half-Kelly sizing toggle & dynamics (`KELLY <GO>`), rolling 6-month Information Coefficient (`IC <GO>`), Dynamic IC Re-weighting, Supply-Chain Alpha conditioning, and HTML/CSV report downloads.
* **`03 // FACTOR RESEARCH`**: Eight deep-dive quantitative research panes:
  1. `[01] CATTLE CRUSH SPREAD`: Feedlot gross margin ($/head) with regime parity (1.35 neutral, 1.42 Super El Niño).
  2. `[02] CFTC COT POSITIONING`: Commercial hedgers vs managed money net contracts and 3-year percentile index.
  3. `[03] BIOLOGICAL SEASONALITY`: Monthly excess return profile (%) for Live Cattle and Feeder Cattle.
  4. `[04] DROUGHT & MACRO DXY`: US Plains Cattle Pasture Drought Severity Index (0–100) and DXY elasticity.
  5. `[05] ENSO ONI CLIMATOLOGY`: NOAA ONI SST Anomaly historical curve and 5-channel transmission matrix.
  6. `[06] CORN VELOCITY SPREAD (v2.0)`: Cross-asset corn price momentum (20d/60d) as leading feedlot margin indicator and parity equilibrium bands.
  7. `[07] ML ENSEMBLE ARCHITECTURE (v2.0)`: Three-layer stacked meta-pipeline (HistGB + RF + ExtraTrees → LogisticRegression), live persisted artifact OOS accuracy/ROC-AUC/Brier diagnostics, reliability calibration curve, and horizon sensitivity sweep.
  8. `[08] OPTIONS & LRP HEDGE (v2.2)`: Black-76 CME futures options pricer, analytical Greeks, implied volatility solver, and USDA LRP subsidized floor vs. zero-cost collar payoff curves.
* **`04 // PAPER PORTFOLIO`**: Persistent simulated portfolio accounting engine with multi-asset margin utilization, broker adapter status, CSV blotter export, and alert audit log (`ALERT <GO>`).
* **`05 // CME SPECS & ARCH`**: Exchange contract specifications matrix and 100% free data pipeline architecture.
* **`06 // GLOBAL SUPPLY CHAIN & AIS`**: Global physical bovine intelligence, maritime tracking, and industry economics desk (`ui/supply_chain_view.py`).

*For detailed startup, shutdown, background running, mobile LAN access, and troubleshooting commands across Windows, Linux, and macOS, see [`DASHBOARD_COMMANDS.md`](DASHBOARD_COMMANDS.md).*

---

## 6. Quickstart Guide

### 1. Installation & Development Environments

#### Option A: Local Python Environment
The entire platform relies solely on open-source packages:
```bash
pip install -r requirements.txt
```

#### Option B: Turnkey VS Code Dev Container (Docker)
Project MOO includes a pre-configured `.devcontainer/devcontainer.json` for isolated zero-setup execution:
1. Open this repository in VS Code with the **Dev Containers** extension installed.
2. When prompted, click **"Reopen in Container"** (or press `F1` / `Ctrl+Shift+P` > `Dev Containers: Reopen in Container`).
3. VS Code launches an isolated Debian Python 3.11 environment with all system and Python dependencies installed and auto-starts Streamlit on port `8501`.
4. **Terminal Prompt Note**: Inside the container, the integrated terminal opens Linux Bash showing `vscode ➜ /workspaces/moo (main) $` (`vscode` user, `/workspaces/moo` mount path) instead of Windows PowerShell.
5. **Switching Back to Host**: To return to your Windows host PowerShell at any time, click the remote status indicator in the bottom-left corner of VS Code (`>< Dev Container`) and select **"Reopen Folder Locally"**.

### 2. Live Alpha Scan (CLI)
```bash
# Scan with Super El Nino climatology compensation (Default)
python main.py --mode scan --enso super_elnino

# Scan under neutral climatology
python main.py --mode scan --enso neutral
```

### 3. Historical Backtest
```bash
# Directional Multi-Factor Strategy on Live Cattle
python main.py --mode backtest --symbol LE=F --start-date 2018-01-01 --enso super_elnino

# Feeder vs Live Statistical Arbitrage Spread Trading
python main.py --mode backtest --symbol LE=F --strategy spread_trading --enso super_elnino

# Fast backtest disabling ML walk-forward loop
python main.py --mode backtest --symbol LE=F --no-ml

# Multi-asset portfolio backtest with Half-Kelly sizing, CME roll friction & supply-chain conditioning
python main.py --mode backtest --portfolio --kelly --roll --supply-chain --no-ml
```

### 4. Bloomberg Terminal Web Dashboard
```bash
python main.py --mode dashboard
# or
streamlit run ui/app.py
```

Open your browser at `http://localhost:8501`.

### 5. 100% Free Cloud Hosting (Streamlit Community Cloud)
Project MOO is configured for permanent free cloud deployment without credit cards or trial limitations:
1. Push this repository to GitHub:
   ```bash
   git remote add origin https://github.com/<your-username>/moo.git
   git push -u origin main
   ```
2. Connect to [share.streamlit.io](https://share.streamlit.io) via GitHub.
3. Select repository `<your-username>/moo`, branch `main`, and main file `ui/app.py`.
4. Click **Deploy!** Continuous live market quotes, 5-minute cache TTL, and Bloomberg dark terminal styling are pre-configured.

### 6. Simulated Paper Trading Rebalance
```bash
python main.py --mode rebalance --enso super_elnino
```

### 7. Train Walk-Forward ML Alpha Model (v2.0 Stacked Ensemble)
```bash
python main.py --mode train-ml --symbol LE=F
```

### 8. Run Comprehensive Test Suite
```bash
python -m unittest tests/test_all.py
python tests/smoke_test.py
```

---

## 7. Repository Architecture

```
moo/
├── .devcontainer/
│   └── devcontainer.json         # VS Code Dev Container config (Python 3.11 + auto-Streamlit)
├── .streamlit/
│   └── config.toml               # Bloomberg Terminal dark theme & headless server settings
├── .gitignore                    # Python cache, virtual env & OS ignore rules
├── config.py                     # CME specs, global country profiles, vessel fleet & cost benchmarks
├── main.py                       # CLI orchestrator and command dispatcher
├── requirements.txt              # 100% free open-source dependencies (incl. pyarrow)
├── README.md                     # System overview and quickstart guide (v2.2)
├── CONTEXT.md                    # Complete technical context, math, and domain manual
├── DASHBOARD_COMMANDS.md         # Terminal dashboard lifecycle and execution control guide
├── data_cache/                   # Local parquet/pickle cache and simulated portfolio state
│   ├── paper_portfolio.json      # Persistent simulated portfolio ledger
│   └── *.parquet, *.pkl          # Cached price, COT, drought, and ONI series
├── data/
│   ├── __init__.py
│   ├── data_loader.py            # Unified market data loader (live Yahoo Finance + parquet fallback)
│   ├── cot_fetcher.py            # Free CFTC Commitments of Traders downloader & parser
│   ├── macro_fetcher.py          # Free FRED Macro, US Drought Monitor & NOAA ONI loader
│   ├── mock_generator.py         # High-fidelity synthetic 8-asset market generator
│   ├── global_production.py      # Country-level cattle census, breed taxonomy & carcass yields
│   ├── supply_demand.py          # S&D balances, herd phase scores & biosecurity alerts
│   ├── trade_flows.py            # Bilateral trade matrices, corridors & Sankey flow engine
│   ├── maritime_ais.py           # Real-time livestock carrier AIS tracker & welfare telemetry
│   └── news_engine.py            # Agribusiness RSS aggregator & Bloomberg wire engine
├── factors/
│   ├── __init__.py
│   ├── crush_spread.py           # Cattle Crush gross margin & Feeder/Live parity ratio
│   ├── sentiment_cot.py          # Commercial Smart Money index & Speculator crowding
│   ├── seasonality.py            # Biological cattle calendar & empirical climatology
│   ├── macro_weather.py          # Drought severity, NOAA ONI & DXY dollar export elasticity
│   ├── technical.py              # Kalman + MACD + Bollinger Squeeze + CMO + Donchian (v2.0)
│   ├── factor_engine.py          # Composite alpha, IC analytics & vol regime dampener (v2.0)
│   └── industry_costs.py         # Marine insurance, livestock charter, feedlot COG & packer margins
├── models/
│   ├── __init__.py
│   ├── ml_predictor.py           # Stacked Ensemble ML: HistGB + RF + ET + meta-LR, persistence & calibration
│   ├── options_lrp.py            # Black-76 CME futures options pricer & USDA LRP/collar hedging engine
│   └── strategy.py               # Directional & Spread trading with Kelly sizing, alpha filter & supply-chain mod
├── execution/
│   ├── __init__.py
│   ├── alerts.py                 # Signal & drawdown circuit-breaker alert engine with webhook dispatch
│   ├── broker_adapter.py         # Execution adapter interface (Local Paper Sim + optional IBKR TWS)
│   ├── risk_manager.py           # Volatility targeting, Kelly scaling, margin checks, ATR stops & circuit breakers
│   └── paper_trader.py           # Live signal scanner & paper trading portfolio engine
├── backtest/
│   ├── __init__.py
│   ├── backtester.py             # Single-asset & multi-asset portfolio simulator with CME roll friction
│   └── metrics.py                # Institutional tear-sheet metrics, monthly matrix & HTML/CSV exporters
├── ui/
│   ├── __init__.py
│   ├── app.py                    # Bloomberg Terminal UI with Live CME Feeds & Responsive Engine
│   └── supply_chain_view.py      # Workstation 06 UI (Breed map, S&D, Sankey, AIS, Costs, News)
└── tests/
    ├── __init__.py
    ├── test_all.py               # Comprehensive unit & integration test suite (18 tests)
    └── smoke_test.py             # v2.0 quick smoke test for model pipeline validation
```

---

## 8. Institutional Risk Management Specifications

| Parameter | Configuration | Economic Rationale |
| :--- | :--- | :--- |
| **Target Portfolio Volatility** | $15.0\%$ Annualized | Continuous volatility-targeted position sizing |
| **Maximum Portfolio Leverage** | $2.5\times$ Equity | Caps aggregate notional exposure across all open futures contracts |
| **Maximum Position Weight** | $60.0\%$ Portfolio Equity | Restricts single-commodity concentration risk |
| **Live Cattle Multiplier (`LE=F`)** | $\$400.00$ / point ($1\text{c}/\text{lb} = \$400$) | Full 40,000 lb contract value tracking |
| **Feeder Cattle Multiplier (`GF=F`)** | $\$500.00$ / point ($1\text{c}/\text{lb} = \$500$) | Full 50,000 lb contract value tracking |
| **Dynamic Stop Loss** | $2.5 \times \text{ATR}(14)$ ($2.8\times$ in Super El Nino) | Adapts stop distance to market volatility & weather shocks |
| **Trailing Take Profit** | $4.5 \times \text{ATR}(14)$ | Chandelier exit ratcheting after $2.0 \times \text{ATR}$ gain |
| **Soft Drawdown Limit** | $8.0\%$ Peak-to-Trough | Automatically halves target contract sizing |
| **Hard Circuit Breaker** | $15.0\%$ Peak-to-Trough | Forces $100\%$ flat liquidation to cash to protect principal |
| **Signal Smoothing** | EMA-based exponential decay (v2.0) | Replaces hard min-hold with responsive exponential decay |
| **Slippage & Fees** | $2.5\text{ bps} + \$2.50/\text{contract}$ | Realistic transaction friction and clearing fee modeling |
| **Half-Kelly Sizing Hint** | Rolling 60-day win-rate estimate (v2.0) | Guides position fraction from 0.0 to 1.0 based on factor conviction |

---

## 9. License

Released under the MIT Open Source License. 100% Free for personal and quantitative research.
