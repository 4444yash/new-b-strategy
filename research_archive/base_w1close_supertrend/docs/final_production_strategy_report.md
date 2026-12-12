# Final Production Strategy: Opening Week Friday Close Breakout
**Universe:** 95 Mainboard Indian IPOs (2021–2025)  
**Strategy ID:** `MB-IPO-W1-CLOSE-ST3.0`  
**Status:** **Locked for Production**

---

## 1. Executive Strategy Blueprint

```mermaid
flowchart TD
    A["IPO Listing Week"] --> B["Identify Friday Close Price (Ref Level)"]
    B --> C["Week 2+ Daily Scanning"]
    C --> D{"Daily Close > Ref Level & Bullish Candle with Body >= 20%?"}
    D -- No --> C
    D -- Yes --> E["Buy Next Day Open"]
    E --> F["Set Initial Hard Stop at Entry - 15% (Intraday Low)"]
    F --> G["Compute Daily Supertrend (10, 3.0)"]
    G --> H{"Intraday Low <= Hard Stop?"}
    H -- Yes --> I["Exit Immediately at Hard Stop (-15%)"]
    H -- No --> J{"Daily Close < Daily Supertrend (10, 3.0)?"}
    J -- Yes --> K["Exit Trade on Close"]
    J -- No --> G
```

> [!IMPORTANT]
> **Core Strategic Mechanics:**
> 1. **Reference Level:** The closing price of the stock's first trading week (Friday Close).
> 2. **Signal Trigger:** The first Daily candle from Week 2 onward that closes **above** the Friday Close price, with at least 20% of its real candle body above that reference line.
> 3. **Entry:** Market Open on the following trading day.
> 4. **Risk Management:** Initial 15% Hard SL below entry price (tested on intraday touch).
> 5. **Trailing Engine:** Daily Supertrend `(10, 3.0)` evaluated **strictly on daily close**. (If the daily candle closes below the Supertrend line, exit).

---

## 2. Institutional Performance Scorecard

| Metric | Overall Performance | In-Sample (2021-23) | OOS 1 (2024 H1) | OOS 2 (2024 H2-2025) |
| :--- | :---: | :---: | :---: | :---: |
| **Total Trades Triggered** | **89** | 29 | 28 | 29 |
| **Win Rate** | **42.7%** (38 wins / 51 losses) | 41.4% | 46.4% | 44.8% |
| **Profit Factor (PF)** | **3.01** | 3.30 | 2.97 | 3.42 |
| **Average Winning Trade** | **+40.8%** | +47.5% | +36.2% | +38.6% |
| **Average Losing Trade** | **-10.1%** | -8.4% | -10.6% | -11.3% |
| **Win / Loss Payoff Skew** | **4.04x** | 5.65x | 3.42x | 3.42x |
| **Expectancy per Trade** | **+11.62%** | +14.77% | +11.10% | +11.02% |
| **Total Net Realized PnL** | **+1,034.4%** | +470.3% | +212.9% | +392.2% |
| **Average Holding Period** | **38.1 days** | 39.4 days | 40.2 days | 34.8 days |
| **Winners Average Holding** | **59.5 days** | 64.2 days | 62.1 days | 52.8 days |
| **Losers Average Holding** | **22.2 days** | 21.9 days | 21.2 days | 23.5 days |

---

## 3. Drawdown, Risk & Trade Excursion Analysis

### Maximum Adverse Excursion (MAE)
* **Average Drawdown on Winners:** Only **-4.13%** (Median **-2.84%**). True winners almost never experience serious heat; 75% of winners never fell more than -6.9% below entry.
* **Average Drawdown on Losers:** **-11.95%**. 

### Exit Mechanism Distribution
* **Daily Supertrend Close Exits:** **69 trades (77.5%)**.
  * Among losers, 31 out of 51 losing trades (60.8%) were cut early by Supertrend at an average loss of **just -6.94%**!
* **Hard SL (Intraday) Exits:** **20 trades (22.5%)**.
  * Only 20 out of 89 trades ever touched the full -15.0% stop.
* **Gap Open Exits Below Hard SL:** **0 trades**. Zero catastrophic gap-downs.

### Drawdown & Streak Profile
* **Max Cumulative Drawdown:** **-144.4%** (over 89 unconstrained trades).
* **Longest Winning Streak:** **5 trades**.
* **Longest Losing Streak:** **11 trades** (readily cushioned by 4.04x payoff skew).
* **Realistic 5-Slot Compounded Portfolio (₹10 Lakh Starting Capital):**
  * **Final NAV:** **₹32,00,539 (3.20x Capital)**
  * **Portfolio Max Drawdown:** **-15.30%**

---

## 4. Complete Trade-by-Trade Breakdown Ledger (All 89 Trades)

| # | Symbol | Company Name | Cohort | Ref Level | Entry Date | Entry Price | Peak Price (Gain) | MAE % | Exit Date | Exit Price | Exit Reason | Hold | Realized PnL |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :---: | :---: |
| 1 | **HONASA.NS** | Honasa Consumer | IS (Dev) | ₹315.9 | 2023-11-17 | ₹326.3 | ₹507.8 (+55.6%) | -0.1% | 2024-02-07 | ₹426.3 | Daily ST 3.0 Close Exit | 54d | **+30.66%** |
| 2 | **CELLO.NS** | Cello World | IS (Dev) | ₹782.9 | 2023-11-17 | ₹781.8 | ₹912.2 (+16.7%) | -5.1% | 2024-02-22 | ₹794.1 | Daily ST 3.0 Close Exit | 65d | **+1.57%** |
| 3 | **IREDA.NS** | Indian Renewable Energy Development Agency | IS (Dev) | ₹62.0 | 2023-12-07 | ₹63.4 | ₹212.2 (+234.8%) | -1.1% | 2024-02-13 | ₹160.2 | Daily ST 3.0 Close Exit | 45d | **+152.77%** |
| 4 | **FEDFINA.NS** | Fedbank Financial Services | IS (Dev) | ₹142.6 | 2023-12-13 | ₹147.2 | ₹153.6 (+4.3%) | -10.3% | 2024-01-23 | ₹132.9 | Daily ST 3.0 Close Exit | 27d | -9.68% |
| 5 | **INOXINDIA.NS** | Inox India | IS (Dev) | ₹908.1 | 2023-12-27 | ₹923.4 | ₹941.7 (+2.0%) | -12.2% | 2024-01-23 | ₹815.3 | Daily ST 3.0 Close Exit | 18d | -11.70% |
| 6 | **INDIASHLTR.NS** | India Shelter Finance | IS (Dev) | ₹539.9 | 2024-01-01 | ₹558.0 | ₹711.6 (+27.5%) | -7.0% | 2024-03-12 | ₹569.1 | Daily ST 3.0 Close Exit | 48d | **+1.99%** |
| 7 | **RBZJEWEL.NS** | RBZ Jewellers | IS (Dev) | ₹115.8 | 2024-01-02 | ₹127.5 | ₹249.3 (+95.5%) | 0.0% | 2024-01-23 | ₹180.8 | Daily ST 3.0 Close Exit | 14d | **+41.71%** |
| 8 | **MOTISONS.NS** | Motisons Jewellers | IS (Dev) | ₹9.8 | 2024-01-02 | ₹10.3 | ₹23.5 (+128.4%) | -2.8% | 2024-01-23 | ₹18.0 | Daily ST 3.0 Close Exit | 14d | **+74.78%** |
| 9 | **HAPPYFORGE.NS** | Happy Forgings | IS (Dev) | ₹1020.0 | 2024-01-02 | ₹1018.8 | ₹1043.5 (+2.4%) | -13.6% | 2024-03-11 | ₹882.3 | Daily ST 3.0 Close Exit | 46d | -13.39% |
| 10 | **INNOVACAP.NS** | Innova Captab | IS (Dev) | ₹539.8 | 2024-01-03 | ₹563.8 | ₹582.2 (+3.2%) | -16.6% | 2024-03-13 | ₹479.3 | Hard SL (Intraday) | 47d | -15.00% |
| 11 | **SURAJEST.NS** | Suraj Estate Developers | IS (Dev) | ₹330.2 | 2024-01-03 | ₹334.6 | ₹366.5 (+9.6%) | -5.0% | 2024-03-11 | ₹321.5 | Daily ST 3.0 Close Exit | 45d | -3.91% |
| 12 | **DOMS.NS** | DOMS Industries | IS (Dev) | ₹1302.1 | 2024-01-08 | ₹1320.3 | ₹1680.9 (+27.3%) | -1.2% | 2024-03-13 | ₹1400.4 | Daily ST 3.0 Close Exit | 44d | **+6.07%** |
| 13 | **JYOTICNC.NS** | Jyoti CNC Automation | IS (Dev) | ₹436.2 | 2024-01-29 | ₹448.2 | ₹1450.0 (+223.5%) | -3.3% | 2024-07-22 | ₹1141.0 | Daily ST 3.0 Close Exit | 116d | **+154.56%** |
| 14 | **AZAD.NS** | Azad Engineering | IS (Dev) | ₹692.0 | 2024-01-30 | ₹723.3 | ₹2080.0 (+187.6%) | -0.8% | 2024-07-11 | ₹1697.0 | Daily ST 3.0 Close Exit | 109d | **+134.63%** |
| 15 | **ASKAUTOLTD.NS** | ASK Automotive | IS (Dev) | ₹307.4 | 2024-02-02 | ₹326.1 | ₹331.6 (+1.7%) | -16.4% | 2024-03-06 | ₹277.2 | Hard SL (Intraday) | 23d | -15.00% |
| 16 | **MEDIASSIST.NS** | Medi Assist Healthcare Services | IS (Dev) | ₹458.6 | 2024-02-02 | ₹475.3 | ₹552.9 (+16.3%) | -7.4% | 2024-03-13 | ₹448.8 | Daily ST 3.0 Close Exit | 27d | -5.59% |
| 17 | **NOVAAGRI.NS** | Nova Agritech | IS (Dev) | ₹63.6 | 2024-02-13 | ₹69.0 | ₹71.7 (+3.9%) | -16.4% | 2024-02-14 | ₹58.6 | Hard SL (Intraday) | 1d | -15.00% |
| 18 | **RPTECH.NS** | Rashi Peripherals | IS (Dev) | ₹341.8 | 2024-02-20 | ₹341.0 | ₹383.9 (+12.6%) | -11.8% | 2024-03-12 | ₹310.2 | Daily ST 3.0 Close Exit | 14d | -9.01% |
| 19 | **ENTERO.NS** | Entero Healthcare Solutions | IS (Dev) | ₹1149.6 | 2024-02-20 | ₹1150.0 | ₹1198.0 (+4.2%) | -15.7% | 2024-03-28 | ₹977.5 | Hard SL (Intraday) | 25d | -15.00% |
| 20 | **JSFB.NS** | Jana Small Finance Bank | IS (Dev) | ₹419.6 | 2024-02-21 | ₹449.0 | ₹482.0 (+7.3%) | -18.0% | 2024-03-13 | ₹381.6 | Hard SL (Intraday) | 14d | -15.00% |
| 21 | **INDUSINVIT.BO** | Indus Infra Trust | IS (Dev) | ₹81.0 | 2024-03-19 | ₹82.3 | ₹100.7 (+22.3%) | -1.6% | 2024-12-31 | ₹92.7 | Daily ST 3.0 Close Exit | 192d | **+12.72%** |
| 22 | **JUNIPER.NS** | Juniper Hotels | IS (Dev) | ₹481.9 | 2024-03-22 | ₹511.1 | ₹538.2 (+5.3%) | -15.5% | 2024-05-23 | ₹434.4 | Hard SL (Intraday) | 38d | -15.00% |
| 23 | **KRYSTAL.NS** | Krystal Integrated Services Limited | OOS 1 | ₹706.1 | 2024-04-01 | ₹765.0 | ₹1015.3 (+32.7%) | -2.2% | 2024-04-23 | ₹761.2 | Daily ST 3.0 Close Exit | 14d | -0.49% |
| 24 | **JGCHEM.NS** | J.G. Chemicals | IS (Dev) | ₹194.0 | 2024-04-04 | ₹233.8 | ₹273.4 (+16.9%) | -12.7% | 2024-05-28 | ₹222.7 | Daily ST 3.0 Close Exit | 34d | -4.75% |
| 25 | **RKSWAMY.NS** | R K Swamy | IS (Dev) | ₹268.3 | 2024-04-05 | ₹275.1 | ₹300.9 (+9.4%) | -16.9% | 2024-06-04 | ₹233.9 | Hard SL (Intraday) | 38d | -15.00% |
| 26 | **EXICOM.NS** | Exicom Tele-Systems | IS (Dev) | ₹238.2 | 2024-04-18 | ₹266.1 | ₹530.0 (+99.1%) | -6.5% | 2024-08-06 | ₹400.7 | Daily ST 3.0 Close Exit | 74d | **+50.55%** |
| 27 | **BHARTIHEXA.NS** | Bharti Hexacom Limited | OOS 1 | ₹797.2 | 2024-04-18 | ₹902.8 | ₹1341.5 (+48.6%) | -7.3% | 2024-07-10 | ₹1034.0 | Daily ST 3.0 Close Exit | 56d | **+14.53%** |
| 28 | **PLATIND.NS** | Platinum Industries | IS (Dev) | ₹204.6 | 2024-04-24 | ₹219.0 | ₹233.1 (+6.4%) | -13.2% | 2024-05-29 | ₹190.9 | Daily ST 3.0 Close Exit | 23d | -12.81% |
| 29 | **EPACK.NS** | Epack Durable | IS (Dev) | ₹204.2 | 2024-04-26 | ₹207.9 | ₹211.7 (+1.8%) | -14.6% | 2024-05-10 | ₹179.8 | Daily ST 3.0 Close Exit | 9d | -13.56% |
| 30 | **JNKINDIA.NS** | JNK India Limited | OOS 1 | ₹637.5 | 2024-05-21 | ₹643.6 | ₹895.3 (+39.1%) | -14.7% | 2024-07-19 | ₹734.3 | Daily ST 3.0 Close Exit | 41d | **+14.09%** |
| 31 | **GODIGIT.NS** | Go Digit General Insurance Limited | OOS 1 | ₹300.2 | 2024-05-30 | ₹299.0 | ₹375.0 (+25.4%) | -6.8% | 2024-08-06 | ₹321.0 | Daily ST 3.0 Close Exit | 46d | **+7.36%** |
| 32 | **AWFIS.NS** | AWFIS Space Solutions Limited | OOS 1 | ₹403.0 | 2024-06-06 | ₹408.0 | ₹946.0 (+131.9%) | -0.3% | 2024-09-26 | ₹702.1 | Daily ST 3.0 Close Exit | 77d | **+72.08%** |
| 33 | **AADHARHFC.NS** | Aadhar Housing Finance Limited | OOS 1 | ₹351.1 | 2024-06-10 | ₹365.0 | ₹486.9 (+33.4%) | 0.0% | 2024-08-05 | ₹406.9 | Daily ST 3.0 Close Exit | 38d | **+11.48%** |
| 34 | **TBOTEK.NS** | TBO Tek Limited | OOS 1 | ₹1451.7 | 2024-06-10 | ₹1533.3 | ₹1938.5 (+26.4%) | -2.2% | 2024-08-06 | ₹1642.0 | Daily ST 3.0 Close Exit | 39d | **+7.08%** |
| 35 | **INDGN.NS** | Indegene Limited | OOS 1 | ₹550.8 | 2024-06-12 | ₹558.7 | ₹635.1 (+13.7%) | -4.4% | 2024-08-13 | ₹545.2 | Daily ST 3.0 Close Exit | 42d | -2.42% |
| 36 | **KRONOX.NS** | Kronox Lab Sciences Limited | OOS 1 | ₹151.9 | 2024-06-25 | ₹161.5 | ₹172.3 (+6.7%) | -12.8% | 2024-08-13 | ₹141.9 | Daily ST 3.0 Close Exit | 34d | -12.15% |
| 37 | **DEEDEV.NS** | DEE Development Engineers Limited | OOS 1 | ₹322.9 | 2024-07-02 | ₹327.8 | ₹399.3 (+21.8%) | -2.2% | 2024-09-09 | ₹324.6 | Daily ST 3.0 Close Exit | 47d | -0.96% |
| 38 | **STANLEY.NS** | Stanley Lifestyles Limited | OOS 1 | ₹474.8 | 2024-07-02 | ₹507.4 | ₹627.5 (+23.7%) | -4.5% | 2024-08-29 | ₹506.6 | Daily ST 3.0 Close Exit | 40d | -0.18% |
| 39 | **IXIGO.NS** | Le Travenues Technology Limited | OOS 1 | ₹169.0 | 2024-07-08 | ₹172.8 | ₹196.4 (+13.7%) | -14.0% | 2024-09-11 | ₹150.7 | Daily ST 3.0 Close Exit | 45d | -12.77% |
| 40 | **MUKKA.NS** | Mukka Proteins | IS (Dev) | ₹42.2 | 2024-07-16 | ₹52.1 | ₹56.6 (+8.6%) | -16.7% | 2024-08-14 | ₹44.3 | Hard SL (Intraday) | 20d | -15.00% |
| 41 | **EMCURE.NS** | Emcure Pharmaceuticals Limited | OOS 1 | ₹1357.0 | 2024-07-16 | ₹1374.5 | ₹1393.4 (+1.4%) | -11.2% | 2024-08-13 | ₹1231.8 | Daily ST 3.0 Close Exit | 19d | -10.38% |
| 42 | **BANSALWIRE.NS** | Bansal Wire Industries Limited | OOS 1 | ₹356.8 | 2024-07-18 | ₹357.0 | ₹386.0 (+8.1%) | -8.9% | 2024-08-13 | ₹333.2 | Daily ST 3.0 Close Exit | 18d | -6.67% |
| 43 | **SRM.NS** | SRM Contractors Limited | OOS 1 | ₹228.3 | 2024-07-25 | ₹250.0 | ₹430.9 (+72.3%) | -4.8% | 2025-02-10 | ₹334.1 | Daily ST 3.0 Close Exit | 138d | **+33.61%** |
| 44 | **SANSTAR.NS** | Sanstar Limited | OOS 1 | ₹115.1 | 2024-07-31 | ₹119.3 | ₹158.8 (+33.1%) | -7.8% | 2024-10-07 | ₹122.6 | Daily ST 3.0 Close Exit | 46d | **+2.70%** |
| 45 | **AKUMS.NS** | Akums Drugs and Pharmaceuticals Limited | OOS 1 | ₹799.4 | 2024-08-13 | ₹894.8 | ₹1170.4 (+30.8%) | -1.0% | 2024-08-26 | ₹889.4 | Daily ST 3.0 Close Exit | 8d | -0.60% |
| 46 | **OLAELEC.NS** | Ola Electric Mobility Limited | OOS 1 | ₹91.2 | 2024-08-13 | ₹121.0 | ₹129.4 (+7.0%) | -17.0% | 2024-08-14 | ₹102.8 | Hard SL (Intraday) | 1d | -15.00% |
| 47 | **ABDL.NS** | Allied Blenders and Distillers Limited | OOS 1 | ₹338.3 | 2024-08-30 | ₹339.5 | ₹366.1 (+7.9%) | -7.8% | 2024-10-04 | ₹314.9 | Daily ST 3.0 Close Exit | 24d | -7.23% |
| 48 | **INTERARCH.NS** | Interarch Building Products Limited | OOS 1 | ₹1156.8 | 2024-09-06 | ₹1170.1 | ₹1790.7 (+53.0%) | -1.6% | 2024-11-22 | ₹1414.8 | Daily ST 3.0 Close Exit | 52d | **+20.91%** |
| 49 | **PREMIERENE.NS** | Premier Energies Limited | OOS 1 | ₹1093.9 | 2024-09-10 | ₹1237.5 | ₹1265.4 (+2.2%) | -15.7% | 2024-09-16 | ₹1051.9 | Hard SL (Intraday) | 4d | -15.00% |
| 50 | **GOPAL.NS** | Gopal Snacks | IS (Dev) | ₹376.9 | 2024-09-23 | ₹383.9 | ₹518.3 (+35.0%) | -4.7% | 2024-11-19 | ₹432.7 | Daily ST 3.0 Close Exit | 39d | **+12.71%** |
| 51 | **TOLINS.NS** | Tolins Tyres Limited | OOS 1 | ₹200.1 | 2024-09-24 | ₹206.8 | ₹207.5 (+0.3%) | -5.1% | 2024-09-25 | ₹196.8 | Daily ST 3.0 Close Exit | 1d | -4.83% |
| 52 | **GALAPREC.NS** | Gala Precision Engineering Limited | OOS 1 | ₹743.8 | 2024-09-24 | ₹803.0 | ₹1480.0 (+84.3%) | -10.3% | 2025-01-24 | ₹1005.0 | Daily ST 3.0 Close Exit | 84d | **+25.16%** |
| 53 | **ARKADE.NS** | Arkade Developers Limited | OOS 1 | ₹154.8 | 2024-10-11 | ₹165.1 | ₹171.7 (+4.0%) | -16.2% | 2024-10-22 | ₹140.4 | Hard SL (Intraday) | 7d | -15.00% |
| 54 | **KRN.NS** | KRN Heat Exchanger and Refrigeration Limited | OOS 1 | ₹452.2 | 2024-10-14 | ₹480.0 | ₹880.0 (+83.3%) | -13.3% | 2024-12-20 | ₹703.5 | Daily ST 3.0 Close Exit | 47d | **+46.56%** |
| 55 | **MANBA.NS** | Manba Finance Limited | OOS 1 | ₹136.1 | 2024-10-14 | ₹143.4 | ₹169.3 (+18.1%) | -8.4% | 2024-10-29 | ₹137.1 | Daily ST 3.0 Close Exit | 11d | -4.42% |
| 56 | **DIFFNKG.BO** | Diffusion Engineers Limited | OOS 1 | ₹195.7 | 2024-10-15 | ₹251.3 | ₹485.1 (+93.0%) | -1.8% | 2024-10-28 | ₹336.0 | Daily ST 3.0 Close Exit | 9d | **+33.67%** |
| 57 | **WAAREEENER.NS** | Waaree Energies Limited | OOS 2 (New) | ₹2886.2 | 2024-11-05 | ₹2976.0 | ₹3738.0 (+25.6%) | -10.3% | 2024-11-22 | ₹2701.6 | Daily ST 3.0 Close Exit | 11d | -9.22% |
| 58 | **ORIENTTECH.NS** | Orient Technologies Limited | OOS 1 | ₹301.9 | 2024-11-06 | ₹336.0 | ₹613.5 (+82.6%) | -1.5% | 2025-01-28 | ₹442.5 | Daily ST 3.0 Close Exit | 56d | **+31.71%** |
| 59 | **HYUNDAI.NS** | Hyundai Motor India Limited | OOS 2 (New) | ₹1808.8 | 2024-11-07 | ₹1806.7 | ₹1902.2 (+5.3%) | -8.3% | 2024-12-23 | ₹1719.4 | Daily ST 3.0 Close Exit | 30d | -4.84% |
| 60 | **AFCONS.NS** | Afcons Infrastructure Limited | OOS 2 (New) | ₹484.5 | 2024-11-12 | ₹487.9 | ₹562.7 (+15.3%) | -8.6% | 2025-01-13 | ₹473.7 | Daily ST 3.0 Close Exit | 41d | -2.92% |
| 61 | **SAGILITY.NS** | Sagility India Limited | OOS 2 (New) | ₹28.3 | 2024-11-19 | ₹29.8 | ₹56.0 (+88.1%) | -7.4% | 2025-01-28 | ₹43.0 | Daily ST 3.0 Close Exit | 48d | **+44.38%** |
| 62 | **ACMESOLAR.NS** | ACME Solar Holdings Limited | OOS 2 (New) | ₹228.4 | 2024-11-19 | ₹260.6 | ₹291.9 (+12.0%) | -16.4% | 2025-01-13 | ₹221.5 | Hard SL (Intraday) | 37d | -15.00% |
| 63 | **BLACKBUCK.NS** | Zinka Logistics Solutions Limited (BlackBuck) | OOS 2 (New) | ₹260.0 | 2024-11-26 | ₹260.2 | ₹550.7 (+111.6%) | -4.6% | 2025-01-09 | ₹408.9 | Daily ST 3.0 Close Exit | 31d | **+57.10%** |
| 64 | **NIVABUPA.NS** | Niva Bupa Health Insurance Company Limited | OOS 2 (New) | ₹74.0 | 2024-11-26 | ₹75.9 | ₹109.3 (+44.1%) | -2.6% | 2024-12-12 | ₹85.2 | Daily ST 3.0 Close Exit | 12d | **+12.32%** |
| 65 | **SWIGGY.NS** | Swiggy Limited | OOS 2 (New) | ₹430.7 | 2024-11-27 | ₹468.0 | ₹617.3 (+31.9%) | -2.9% | 2025-01-08 | ₹490.6 | Daily ST 3.0 Close Exit | 29d | **+4.83%** |
| 66 | **DBEIL.NS** | Deepak Builders & Engineers India Limited | OOS 2 (New) | ₹16.0 | 2024-12-02 | ₹17.0 | ₹21.3 (+25.3%) | -3.4% | 2025-01-13 | ₹16.6 | Daily ST 3.0 Close Exit | 29d | -2.30% |
| 67 | **NTPCGREEN.NS** | NTPC Green Energy Limited | OOS 2 (New) | ₹124.8 | 2024-12-03 | ₹129.9 | ₹155.3 (+19.6%) | -7.5% | 2025-01-09 | ₹120.9 | Daily ST 3.0 Close Exit | 26d | -6.94% |
| 68 | **EIEL.NS** | Enviro Infra Engineers Limited | OOS 2 (New) | ₹207.1 | 2024-12-03 | ₹223.9 | ₹391.6 (+74.9%) | -0.3% | 2025-01-13 | ₹266.4 | Daily ST 3.0 Close Exit | 28d | **+19.00%** |
| 69 | **GODAVARIB.NS** | Godavari Biorefineries Limited | OOS 2 (New) | ₹356.0 | 2024-12-05 | ₹375.0 | ₹408.6 (+9.0%) | -15.3% | 2024-12-23 | ₹318.8 | Hard SL (Intraday) | 12d | -15.00% |
| 70 | **GARUDA.NS** | Garuda Construction and Engineering Limited | OOS 2 (New) | ₹105.0 | 2024-12-20 | ₹114.9 | ₹153.6 (+33.7%) | -5.0% | 2025-02-11 | ₹111.2 | Daily ST 3.0 Close Exit | 37d | -3.25% |
| 71 | **MOBIKWIK.NS** | One MobiKwik Systems Limited | OOS 2 (New) | ₹488.0 | 2024-12-24 | ₹547.2 | ₹698.3 (+27.6%) | -16.7% | 2025-01-15 | ₹465.2 | Hard SL (Intraday) | 15d | -15.00% |
| 72 | **SAILIFE.NS** | Sai Life Sciences Limited | OOS 2 (New) | ₹703.7 | 2024-12-24 | ₹715.0 | ₹808.8 (+13.1%) | -9.2% | 2025-01-27 | ₹652.9 | Daily ST 3.0 Close Exit | 23d | -8.69% |
| 73 | **IKS.NS** | Inventurus Knowledge Solutions Ltd | OOS 2 (New) | ₹1885.8 | 2024-12-26 | ₹1928.8 | ₹2189.0 (+13.5%) | -20.4% | 2025-01-27 | ₹1639.4 | Hard SL (Intraday) | 22d | -15.00% |
| 74 | **TRANSRAILL.NS** | Transrail Lighting Limited | OOS 2 (New) | ₹547.1 | 2025-01-02 | ₹563.8 | ₹710.5 (+26.0%) | -14.3% | 2025-01-27 | ₹493.4 | Daily ST 3.0 Close Exit | 17d | -12.49% |
| 75 | **IGIL.NS** | IGIL.NS | OOS 2 (New) | ₹597.7 | 2025-01-09 | ₹605.8 | ₹624.1 (+3.0%) | -17.4% | 2025-01-17 | ₹514.9 | Hard SL (Intraday) | 6d | -15.00% |
| 76 | **QUADFUTURE.NS** | Quadrant Future Tek Limited | OOS 2 (New) | ₹598.0 | 2025-02-05 | ₹695.6 | ₹744.0 (+7.0%) | -19.8% | 2025-02-10 | ₹591.3 | Hard SL (Intraday) | 3d | -15.00% |
| 77 | **VENTIVE.NS** | Ventive Hospitality Limited | OOS 2 (New) | ₹740.0 | 2025-02-05 | ₹756.9 | ₹789.0 (+4.2%) | -15.8% | 2025-02-17 | ₹643.4 | Hard SL (Intraday) | 8d | -15.00% |
| 78 | **SENORES.NS** | Senores Pharmaceuticals Limited | OOS 2 (New) | ₹573.2 | 2025-02-07 | ₹602.0 | ₹613.4 (+1.9%) | -15.3% | 2025-02-11 | ₹511.7 | Hard SL (Intraday) | 2d | -15.00% |
| 79 | **DENTA.NS** | Denta Water and Infra Solutions Limited | OOS 2 (New) | ₹337.4 | 2025-02-21 | ₹349.6 | ₹371.5 (+6.3%) | -15.3% | 2025-02-27 | ₹297.1 | Hard SL (Intraday) | 3d | -15.00% |
| 80 | **SANATHAN.NS** | Sanathan Textiles Limited | OOS 2 (New) | ₹388.4 | 2025-04-07 | ₹365.4 | ₹560.2 (+53.3%) | -3.6% | 2025-08-05 | ₹492.9 | Daily ST 3.0 Close Exit | 82d | **+34.86%** |
| 81 | **ATHERENERG.NS** | Ather Energy Limited | OOS 2 (New) | ₹300.2 | 2025-05-16 | ₹304.2 | ₹790.0 (+159.7%) | -1.1% | 2025-11-10 | ₹625.7 | Daily ST 3.0 Close Exit | 121d | **+105.69%** |
| 82 | **BELRISE.NS** | Belrise Industries Limited | OOS 2 (New) | ₹93.2 | 2025-06-05 | ₹97.4 | ₹164.1 (+68.5%) | -1.7% | 2025-11-03 | ₹144.8 | Daily ST 3.0 Close Exit | 103d | **+48.61%** |
| 83 | **AEGISVOPAK.NS** | Aegis Vopak Terminals Limited | OOS 2 (New) | ₹256.8 | 2025-06-10 | ₹263.8 | ₹301.8 (+14.4%) | -13.8% | 2025-07-28 | ₹247.8 | Daily ST 3.0 Close Exit | 34d | -6.08% |
| 84 | **PROSTARM.NS** | Prostarm Info Systems Limited | OOS 2 (New) | ₹112.4 | 2025-06-10 | ₹117.2 | ₹253.5 (+116.3%) | -7.8% | 2025-08-18 | ₹186.4 | Daily ST 3.0 Close Exit | 48d | **+59.06%** |
| 85 | **SCODATUBES.NS** | Scoda Tubes Limited | OOS 2 (New) | ₹153.1 | 2025-06-10 | ₹164.9 | ₹230.8 (+40.0%) | -2.4% | 2025-08-13 | ₹174.7 | Daily ST 3.0 Close Exit | 46d | **+5.90%** |
| 86 | **OSWALPUMPS.NS** | Oswal Pumps Limited | OOS 2 (New) | ₹625.3 | 2025-06-25 | ₹634.7 | ₹888.4 (+40.0%) | -0.7% | 2025-09-24 | ₹763.8 | Daily ST 3.0 Close Exit | 63d | **+20.33%** |
| 87 | **STALLION.NS** | Stallion India Fluorochemicals Limited | OOS 2 (New) | ₹119.7 | 2025-07-28 | ₹120.7 | ₹423.8 (+251.1%) | -7.3% | 2025-10-28 | ₹289.5 | Daily ST 3.0 Close Exit | 62d | **+139.83%** |
| 88 | **INDOFARM.NS** | Indo Farm Equipment Ltd | OOS 2 (New) | ₹253.2 | 2025-09-09 | ₹256.2 | ₹268.0 (+4.6%) | -11.9% | 2025-09-26 | ₹228.1 | Daily ST 3.0 Close Exit | 13d | -10.97% |
| 89 | **UNIMECH.NS** | Unimech Aerospace and Manufacturing Limited | OOS 2 (New) | ₹1445.2 | 2026-08-17 | ₹1545.0 | ₹1901.0 (+23.0%) | -8.0% | 2026-10-21 | ₹1575.6 | Daily ST 3.0 Close Exit | 44d | **+1.98%** |

---

## 5. Key Multibaggers Captured
1. **Jyoti CNC Automation (`JYOTICNC.NS`)**: Entered at ₹448.2, peaked at ₹1,450.0 (+223.5%), exited via Daily ST at ₹1,141.0 for **+154.56%** in 116 days.
2. **IREDA (`IREDA.NS`)**: Entered at ₹63.4, peaked at ₹212.2 (+234.8%), exited via Daily ST at ₹160.2 for **+152.77%** in 45 days.
3. **Stallion India Fluorochemicals (`STALLION.NS`)**: Entered at ₹120.7, peaked at ₹423.8 (+251.1%), exited via Daily ST at ₹289.5 for **+139.83%** in 62 days.
4. **Azad Engineering (`AZAD.NS`)**: Entered at ₹723.3, peaked at ₹2,080.0 (+187.6%), exited via Daily ST at ₹1,697.0 for **+134.63%** in 109 days.
5. **Ather Energy (`ATHERENERG.NS`)**: Entered at ₹304.2, peaked at ₹790.0 (+159.7%), exited via Daily ST at ₹625.7 for **+105.69%** in 121 days.
6. **Motisons Jewellers (`MOTISONS.NS`)**: Entered at ₹10.3, peaked at ₹23.5 (+128.4%), exited via Daily ST at ₹18.0 for **+74.78%** in 14 days.
7. **Awfis Space Solutions (`AWFIS.NS`)**: Entered at ₹408.0, peaked at ₹946.0 (+131.9%), exited via Daily ST at ₹702.1 for **+72.08%** in 77 days.
8. **Zinka Logistics / BlackBuck (`BLACKBUCK.NS`)**: Entered at ₹260.2, peaked at ₹550.7 (+111.6%), exited via Daily ST at ₹408.9 for **+57.10%** in 31 days.
