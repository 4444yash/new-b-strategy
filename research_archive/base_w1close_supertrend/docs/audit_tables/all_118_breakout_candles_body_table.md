# Breakout Candle Body Analysis Across All 118 Trades

> [!NOTE]
> **Two Key Definitions of Candle Body %**:
> 1. **Body Gain % (Weekly Price Expansion)**: $\frac{\text{Close} - \text{Open}}{\text{Open}} \times 100\%$ — Measures the net momentum/return generated within the breakout week.
> 2. **Body % of Range (Candle Fullness / Conviction)**: $\frac{|\text{Close} - \text{Open}|}{\text{High} - \text{Low}} \times 100\%$ — Measures how much of the candle's total span was solid real body vs. upper/lower shadow wicks (a 100% reading is a pure Marubozu; low readings mean large rejected wicks or dojis).

--- 

### Key Statistical Discoveries

| Metric | All 118 Trades | Winning Trades (N=40) | Losing Trades (N=78) | Edge Takeaway |
| :--- | :---: | :---: | :---: | :--- |
| **Average Body % of Range** | **68.68%** | **79.74%** | **63.01%** | Winners show **+16.7% fuller bodies** (strong close near high) |
| **Median Body % of Range** | **70.91%** | **80.23%** | **66.91%** | 80% median fullness for winners vs 67% for losers |
| **Average Upper Wick %** | **17.29%** | **11.57%** | **20.22%** | Losers suffer nearly **2x the upper wick rejection** |
| **Average Body Gain %** | **15.95%** | **18.32%** | **14.74%** | Winners open-to-close advance is +3.6% stronger |
| **Median Body Gain %** | **14.87%** | **19.11%** | **12.94%** | Median winner gains +19.1% in breakout week |

#### Performance by Candle Fullness (Body % of Range)

| Body Fullness Tier | Trades | Win Rate | Wins / Losses | Net Realized PnL | Avg PnL / Trade |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Low Body (< 40% - Heavy Wicks / Indecision)** | 18 | **11.1%** | 2W / 16L | **-26.3%** | **-1.46%** |
| **Moderate Body (40% - 60%)** | 19 | **21.1%** | 4W / 15L | **+117.2%** | **+6.17%** |
| **Strong Body (60% - 80%)** | 36 | **38.9%** | 14W / 22L | **+638.3%** | **+17.73%** |
| **Dominant Marubozu (> 80% Fullness)** | 45 | **44.4%** | 20W / 25L | **+1563.7%** | **+34.75%** |

#### Performance by Body Gain % (Net Open-to-Close Advance)

| Body Gain Tier | Trades | Win Rate | Wins / Losses | Net Realized PnL | Avg PnL / Trade |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Sub-5% Body Gain (Weak Creep)** | 15 | **6.7%** | 1W / 14L | **-37.7%** | **-2.51%** |
| **5% to 10% Body Gain** | 19 | **36.8%** | 7W / 12L | **+912.2%** | **+48.01%** |
| **10% to 20% Body Gain** | 42 | **28.6%** | 12W / 30L | **+401.7%** | **+9.56%** |
| **20%+ Mega Body Gain** | 42 | **47.6%** | 20W / 22L | **+1016.8%** | **+24.21%** |

--- 

### Full Table of All 118 Breakout Candle Body Metrics

| # | Symbol | Company Name | Breakout Week | Open (₹) | Close (₹) | Body Gain % | Body / Range % | Upper Wick % | Outcome | Realized PnL |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | [`ACCENTMIC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ACCENTMIC.NS.csv) | Accent Microcell | 2024-01-01 | ₹291.30 | ₹330.59 | **+13.49%** | **50.8%** | 38.9% | LOSS | -14.4% |
| 2 | [`ALPEXSOLAR.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ALPEXSOLAR.NS.csv) | Alpex Solar | 2024-02-19 | ₹380.80 | ₹382.90 | **+0.55%** | **3.6%** | 63.6% | LOSS | -6.3% |
| 3 | [`AMIC.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AMIC.BO.csv) | Amic Forging | 2023-12-11 | ₹290.90 | ₹353.45 | **+21.50%** | **100.0%** | 0.0% | **WIN** | +246.5% |
| 4 | [`APS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/APS.NS.csv) | Australian Premium Solar | 2024-01-22 | ₹154.32 | ₹187.51 | **+21.51%** | **100.0%** | 0.0% | **WIN** | +15.0% |
| 5 | [`ASKAUTOLTD.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ASKAUTOLTD.NS.csv) | ASK Automotive | 2024-06-10 | ₹311.21 | ₹346.09 | **+11.21%** | **74.6%** | 19.5% | **WIN** | +4.3% |
| 6 | [`ATMASTCO.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ATMASTCO.NS.csv) | Atmastco | 2024-02-26 | ₹100.30 | ₹121.85 | **+21.49%** | **100.0%** | 0.0% | **WIN** | +87.7% |
| 7 | [`AVPINFRA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AVPINFRA.NS.csv) | AVP Infracon | 2024-04-01 | ₹80.80 | ₹81.50 | **+0.87%** | **5.2%** | 37.0% | LOSS | -11.1% |
| 8 | [`AZAD.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AZAD.NS.csv) | Azad Engineering | 2024-01-29 | ₹683.65 | ₹945.40 | **+38.29%** | **78.8%** | 20.5% | **WIN** | +71.2% |
| 9 | [`CELLO.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/CELLO.NS.csv) | Cello World | 2024-01-01 | ₹788.28 | ₹849.95 | **+7.82%** | **64.3%** | 25.5% | LOSS | -8.5% |
| 10 | [`DOMS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/DOMS.NS.csv) | DOMS Industries | 2024-01-08 | ₹1,320.32 | ₹1,515.59 | **+14.79%** | **75.7%** | 18.0% | **WIN** | +48.7% |
| 11 | [`EFORCE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/EFORCE.NS.csv) | Electro Force | 2024-01-08 | ₹116.65 | ₹125.75 | **+7.80%** | **31.5%** | 56.2% | LOSS | -10.1% |
| 12 | [`ENTERO.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ENTERO.NS.csv) | Entero Healthcare Solutions | 2024-08-19 | ₹1,259.00 | ₹1,288.85 | **+2.37%** | **44.5%** | 55.4% | LOSS | -2.4% |
| 13 | [`EPACK.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/EPACK.NS.csv) | Epack Durable | 2024-06-24 | ₹226.44 | ₹243.74 | **+7.64%** | **56.0%** | 37.4% | **WIN** | +96.9% |
| 14 | [`ESCONET.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ESCONET.NS.csv) | Esconet Technologies | 2024-07-01 | ₹298.60 | ₹362.85 | **+21.52%** | **83.7%** | 0.0% | LOSS | -17.6% |
| 15 | [`EXICOM.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/EXICOM.NS.csv) | Exicom Tele-Systems | 2024-04-15 | ₹234.00 | ₹291.80 | **+24.70%** | **70.0%** | 20.4% | **WIN** | +20.6% |
| 16 | [`FEDFINA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/FEDFINA.NS.csv) | Fedbank Financial Services | 2025-09-29 | ₹147.35 | ₹154.99 | **+5.18%** | **57.9%** | 17.1% | LOSS | -8.0% |
| 17 | [`GOPAL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/GOPAL.NS.csv) | Gopal Snacks | 2024-09-23 | ₹383.94 | ₹418.25 | **+8.94%** | **47.4%** | 27.8% | LOSS | -12.2% |
| 18 | [`HAPPYFORGE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/HAPPYFORGE.NS.csv) | Happy Forgings | 2024-05-27 | ₹1,090.14 | ₹1,106.05 | **+1.46%** | **27.3%** | 40.7% | LOSS | -5.1% |
| 19 | [`HONASA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/HONASA.NS.csv) | Honasa Consumer | 2023-11-20 | ₹332.88 | ₹472.16 | **+41.84%** | **90.5%** | 7.1% | LOSS | -15.0% |
| 20 | [`IBLFL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/IBLFL.NS.csv) | IBL Finance | 2024-09-09 | ₹64.95 | ₹69.45 | **+6.93%** | **69.2%** | 0.8% | LOSS | -6.5% |
| 21 | [`INDIASHLTR.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/INDIASHLTR.NS.csv) | India Shelter Finance | 2024-01-29 | ₹565.94 | ₹657.46 | **+16.17%** | **57.9%** | 34.2% | LOSS | -15.0% |
| 22 | [`INDUSINVIT.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/INDUSINVIT.BO.csv) | Indus Infra Trust | 2024-03-18 | ₹81.03 | ₹85.84 | **+5.94%** | **84.1%** | 4.5% | **WIN** | +42.5% |
| 23 | [`INM.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/INM.NS.csv) | Interiors & More | 2024-04-08 | ₹282.88 | ₹284.38 | **+0.53%** | **18.9%** | 81.1% | LOSS | -0.7% |
| 24 | [`INNOVACAP.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/INNOVACAP.NS.csv) | Innova Captab | 2024-07-15 | ₹510.19 | ₹556.45 | **+9.07%** | **56.6%** | 30.4% | **WIN** | +63.8% |
| 25 | [`INOXINDIA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/INOXINDIA.NS.csv) | Inox India | 2024-02-05 | ₹905.43 | ₹1,012.77 | **+11.86%** | **57.2%** | 39.3% | LOSS | -6.2% |
| 26 | [`IREDA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/IREDA.NS.csv) | Indian Renewable Energy Development Agency | 2023-12-04 | ₹64.13 | ₹70.01 | **+9.17%** | **48.8%** | 23.4% | **WIN** | +115.5% |
| 27 | [`JGCHEM.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/JGCHEM.NS.csv) | J.G. Chemicals | 2024-04-01 | ₹171.59 | ₹231.56 | **+34.95%** | **85.2%** | 14.8% | LOSS | -15.0% |
| 28 | [`JSFB.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/JSFB.NS.csv) | Jana Small Finance Bank | 2024-02-19 | ₹437.10 | ₹458.65 | **+4.93%** | **40.0%** | 43.3% | LOSS | -6.6% |
| 29 | [`JUNIPER.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/JUNIPER.NS.csv) | Juniper Hotels | 2024-03-18 | ₹456.40 | ₹505.45 | **+10.75%** | **59.5%** | 24.3% | LOSS | -12.3% |
| 30 | [`JYOTICNC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/JYOTICNC.NS.csv) | Jyoti CNC Automation | 2024-01-29 | ₹448.20 | ₹586.10 | **+30.77%** | **66.8%** | 26.1% | **WIN** | +86.1% |
| 31 | [`KALYANI.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/KALYANI.BO.csv) | Kalyani Cast-Tech | 2023-11-20 | ₹291.15 | ₹353.75 | **+21.50%** | **100.0%** | 0.0% | **WIN** | +30.0% |
| 32 | [`KLL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/KLL.NS.csv) | Kaushalya Logistics | 2024-08-19 | ₹121.50 | ₹137.05 | **+12.80%** | **54.5%** | 29.4% | LOSS | -15.0% |
| 33 | [`KONSTELEC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/KONSTELEC.NS.csv) | Konstelec Engineers | 2024-02-05 | ₹223.70 | ₹257.15 | **+14.95%** | **69.6%** | 30.4% | LOSS | -10.5% |
| 34 | [`LGHL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/LGHL.NS.csv) | Laxmi Goldorna | 2023-10-09 | ₹44.79 | ₹51.25 | **+14.42%** | **100.0%** | 0.0% | **WIN** | +115.5% |
| 35 | [`MEDIASSIST.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/MEDIASSIST.NS.csv) | Medi Assist Healthcare Services | 2024-04-01 | ₹497.84 | ₹549.75 | **+10.43%** | **67.1%** | 9.5% | LOSS | -12.3% |
| 36 | [`MEGATHERM.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/MEGATHERM.NS.csv) | Megatherm Induction | 2024-02-12 | ₹265.20 | ₹298.50 | **+12.56%** | **86.5%** | 0.0% | LOSS | -14.4% |
| 37 | [`MOTISONS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/MOTISONS.NS.csv) | Motisons Jewellers | 2024-01-01 | ₹9.93 | ₹12.52 | **+26.08%** | **85.8%** | 0.0% | **WIN** | +15.1% |
| 38 | [`MUKKA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/MUKKA.NS.csv) | Mukka Proteins | 2024-07-15 | ₹41.47 | ₹48.48 | **+16.90%** | **44.5%** | 51.3% | LOSS | -15.0% |
| 39 | [`MVKAGRO.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/MVKAGRO.NS.csv) | M.V.K. Agro Food Product | 2025-05-19 | ₹85.80 | ₹92.80 | **+8.16%** | **100.0%** | 0.0% | **WIN** | +645.9% |
| 40 | [`NOVAAGRI.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/NOVAAGRI.NS.csv) | Nova Agritech | 2024-02-12 | ₹65.60 | ₹65.65 | **+0.08%** | **0.3%** | 43.3% | LOSS | -11.3% |
| 41 | [`OWAIS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/OWAIS.NS.csv) | Owais Metal and Mineral Processing | 2024-03-18 | ₹263.32 | ₹407.21 | **+54.64%** | **90.4%** | 9.6% | **WIN** | +184.7% |
| 42 | [`PESB.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/PESB.BO.csv) | Pune e-Stock Broking | 2024-04-22 | ₹124.90 | ₹141.78 | **+13.51%** | **85.2%** | 12.8% | **WIN** | +7.5% |
| 43 | [`PLATIND.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/PLATIND.NS.csv) | Platinum Industries | 2024-07-15 | ₹237.90 | ₹248.60 | **+4.50%** | **28.6%** | 62.5% | **WIN** | +51.5% |
| 44 | [`PRATHAM.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/PRATHAM.NS.csv) | Pratham EPC Projects | 2024-04-08 | ₹112.30 | ₹136.25 | **+21.33%** | **79.4%** | 0.0% | **WIN** | +110.3% |
| 45 | [`RBZJEWEL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/RBZJEWEL.NS.csv) | RBZ Jewellers | 2024-01-01 | ₹116.25 | ₹146.75 | **+26.24%** | **98.4%** | 0.0% | LOSS | -15.0% |
| 46 | [`RKSWAMY.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/RKSWAMY.NS.csv) | R K Swamy | 2024-04-01 | ₹270.04 | ₹290.67 | **+7.64%** | **54.9%** | 27.2% | LOSS | -10.7% |
| 47 | [`ROXHITECH.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ROXHITECH.NS.csv) | ROX Hi-Tech | 2023-11-20 | ₹152.65 | ₹172.15 | **+12.77%** | **43.0%** | 29.4% | LOSS | -15.0% |
| 48 | [`RPTECH.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/RPTECH.NS.csv) | Rashi Peripherals | 2024-07-01 | ₹326.04 | ₹401.40 | **+23.11%** | **76.0%** | 16.3% | LOSS | -15.0% |
| 49 | [`SADHAV.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SADHAV.NS.csv) | Sadhav Shipping | 2024-03-04 | ₹156.20 | ₹180.80 | **+15.75%** | **100.0%** | 0.0% | LOSS | -15.0% |
| 50 | [`SHREE.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SHREE.BO.csv) | SHREE.BO | 2024-01-22 | ₹210.00 | ₹255.20 | **+21.52%** | **100.0%** | 0.0% | **WIN** | +5.9% |
| 51 | [`SJLOGISTIC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SJLOGISTIC.NS.csv) | SJ Logistics | 2024-01-01 | ₹167.45 | ₹190.35 | **+13.68%** | **63.2%** | 15.6% | **WIN** | +196.8% |
| 52 | [`SONAMAC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SONAMAC.NS.csv) | Sona Machinery | 2024-04-22 | ₹131.95 | ₹140.90 | **+6.78%** | **63.7%** | 36.3% | LOSS | -7.1% |
| 53 | [`SUPREMEPWR.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SUPREMEPWR.NS.csv) | Supreme Power Equipment | 2024-01-01 | ₹108.00 | ₹131.25 | **+21.53%** | **70.5%** | 0.0% | LOSS | -15.0% |
| 54 | [`SURAJEST.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SURAJEST.NS.csv) | Suraj Estate Developers | 2024-01-08 | ₹354.55 | ₹355.10 | **+0.16%** | **2.2%** | 30.9% | LOSS | -4.9% |
| 55 | [`TRANSTEEL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/TRANSTEEL.NS.csv) | Transteel Seating | 2025-05-12 | ₹114.85 | ₹127.00 | **+10.58%** | **64.6%** | 28.7% | LOSS | -10.6% |
| 56 | [`WTICAB.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/WTICAB.NS.csv) | Wise Travel India | 2024-02-26 | ₹222.25 | ₹244.15 | **+9.85%** | **73.0%** | 2.8% | LOSS | -10.0% |
| 57 | [`ZENITHDRUG.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ZENITHDRUG.NS.csv) | Zenith Drugs | 2024-09-09 | ₹106.62 | ₹133.57 | **+25.28%** | **66.8%** | 33.2% | LOSS | -15.0% |
| 58 | [`KPGEL.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/KPGEL.BO.csv) | KP Green Engineering Limited | 2024-03-25 | ₹220.01 | ₹242.51 | **+10.23%** | **100.0%** | 0.0% | **WIN** | +106.2% |
| 59 | [`KRYSTAL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/KRYSTAL.NS.csv) | Krystal Integrated Services Limited | 2024-04-01 | ₹765.01 | ₹852.28 | **+11.41%** | **90.6%** | 9.4% | LOSS | -11.0% |
| 60 | [`CHATHA.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/CHATHA.BO.csv) | Chatha Foods Limited | 2024-04-01 | ₹69.18 | ₹83.92 | **+21.31%** | **81.0%** | 0.0% | **WIN** | +20.6% |
| 61 | [`TRUST.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/TRUST.NS.csv) | Trust Fintech Limited | 2024-04-08 | ₹164.22 | ₹190.03 | **+15.72%** | **100.0%** | 0.0% | LOSS | -3.9% |
| 62 | [`TAC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/TAC.NS.csv) | TAC Infosec Limited | 2024-04-15 | ₹271.00 | ₹318.80 | **+17.64%** | **89.8%** | 0.0% | **WIN** | +41.4% |
| 63 | [`YASHOPTICS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/YASHOPTICS.NS.csv) | Yash Optics & Lens Limited | 2024-04-15 | ₹83.11 | ₹97.60 | **+17.43%** | **100.0%** | 0.0% | LOSS | -15.0% |
| 64 | [`CGRAPHICS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/CGRAPHICS.NS.csv) | Creative Graphics Solutions India Limited | 2024-04-15 | ₹170.00 | ₹213.55 | **+25.62%** | **99.9%** | 0.0% | LOSS | -15.0% |
| 65 | [`BHARTIHEXA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/BHARTIHEXA.NS.csv) | Bharti Hexacom Limited | 2024-04-15 | ₹769.95 | ₹928.40 | **+20.58%** | **69.5%** | 29.4% | **WIN** | +79.7% |
| 66 | [`TGL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/TGL.NS.csv) | Teerth Gopicon Limited | 2024-04-22 | ₹151.85 | ₹184.45 | **+21.47%** | **100.0%** | 0.0% | **WIN** | +121.2% |
| 67 | [`DCG.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/DCG.NS.csv) | DCG Cables & Wires Limited | 2024-04-29 | ₹87.45 | ₹99.95 | **+14.29%** | **66.8%** | 26.5% | LOSS | -15.3% |
| 68 | [`ALUWIND.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ALUWIND.NS.csv) | Aluwind Architectural Limited | 2024-04-29 | ₹46.20 | ₹51.00 | **+10.39%** | **62.3%** | 35.1% | LOSS | -12.4% |
| 69 | [`GODIGIT.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/GODIGIT.NS.csv) | Go Digit General Insurance Limited | 2024-06-03 | ₹300.25 | ₹339.50 | **+13.07%** | **46.0%** | 28.6% | LOSS | -15.0% |
| 70 | [`TBOTEK.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/TBOTEK.NS.csv) | TBO Tek Limited | 2024-06-03 | ₹1,438.00 | ₹1,525.50 | **+6.08%** | **25.5%** | 14.2% | LOSS | -15.0% |
| 71 | [`PRLIND.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/PRLIND.NS.csv) | Premier Roadlines Limited | 2024-06-03 | ₹93.80 | ₹103.75 | **+10.61%** | **26.0%** | 8.4% | LOSS | -11.6% |
| 72 | [`AIMTRON.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AIMTRON.NS.csv) | Aimtron Electronics Limited | 2024-06-10 | ₹278.95 | ₹338.90 | **+21.49%** | **100.0%** | 0.0% | **WIN** | +44.0% |
| 73 | [`TBI.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/TBI.NS.csv) | TBI Corn Limited | 2024-06-10 | ₹218.25 | ₹265.20 | **+21.51%** | **88.2%** | 0.0% | LOSS | -18.1% |
| 74 | [`ZTECH.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ZTECH.NS.csv) | Z-Tech (India) Limited | 2024-06-10 | ₹121.50 | ₹147.55 | **+21.44%** | **100.0%** | 0.0% | **WIN** | +132.9% |
| 75 | [`BEACON.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/BEACON.NS.csv) | Beacon Trusteeship Limited | 2024-06-10 | ₹92.80 | ₹98.95 | **+6.63%** | **41.5%** | 0.0% | LOSS | -6.3% |
| 76 | [`AWFIS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AWFIS.NS.csv) | AWFIS Space Solutions Limited | 2024-06-10 | ₹448.50 | ₹483.35 | **+7.77%** | **59.5%** | 14.4% | **WIN** | +18.3% |
| 77 | [`VILAS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/VILAS.NS.csv) | Vilas Transcore Limited | 2024-06-10 | ₹252.95 | ₹296.15 | **+17.08%** | **79.0%** | 1.0% | **WIN** | +39.7% |
| 78 | [`AADHARHFC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AADHARHFC.NS.csv) | Aadhar Housing Finance Limited | 2024-06-10 | ₹365.00 | ₹420.15 | **+15.11%** | **82.5%** | 17.5% | LOSS | -13.1% |
| 79 | [`EMMIL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/EMMIL.NS.csv) | Energy-Mission Machineries (India) Limited | 2024-06-10 | ₹308.00 | ₹409.85 | **+33.07%** | **99.5%** | 0.5% | LOSS | -15.0% |
| 80 | [`STAL.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/STAL.BO.csv) | Storage Technologies & Automation Limited | 2024-06-10 | ₹139.99 | ₹172.73 | **+23.39%** | **54.2%** | 36.0% | LOSS | -15.0% |
| 81 | [`JNKINDIA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/JNKINDIA.NS.csv) | JNK India Limited | 2024-06-17 | ₹678.55 | ₹859.51 | **+26.67%** | **90.7%** | 9.3% | LOSS | -16.1% |
| 82 | [`K2INFRA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/K2INFRA.NS.csv) | K2 Infragen Limited | 2024-06-17 | ₹152.00 | ₹239.90 | **+57.83%** | **97.8%** | 0.0% | LOSS | -15.0% |
| 83 | [`ABSMARINE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ABSMARINE.NS.csv) | ABS Marine Services Limited | 2024-06-24 | ₹285.00 | ₹362.00 | **+27.02%** | **69.4%** | 30.6% | LOSS | -15.0% |
| 84 | [`GEMENVIRO.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/GEMENVIRO.BO.csv) | Gem Enviro Management Limited | 2024-07-01 | ₹170.75 | ₹207.43 | **+21.48%** | **100.0%** | 0.0% | LOSS | -15.0% |
| 85 | [`DFPL.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/DFPL.BO.csv) | Dindigul Farm Product Limited | 2024-07-01 | ₹113.00 | ₹144.20 | **+27.61%** | **85.0%** | 0.0% | LOSS | -15.0% |
| 86 | [`GPECO.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/GPECO.NS.csv) | GP Eco Solutions India Limited | 2024-07-08 | ₹435.00 | ₹440.40 | **+1.24%** | **6.7%** | 0.0% | LOSS | -15.3% |
| 87 | [`DEEDEV.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/DEEDEV.NS.csv) | DEE Development Engineers Limited | 2024-07-08 | ₹366.10 | ₹379.72 | **+3.72%** | **38.2%** | 37.5% | LOSS | -6.5% |
| 88 | [`STANLEY.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/STANLEY.NS.csv) | Stanley Lifestyles Limited | 2024-07-08 | ₹513.00 | ₹590.05 | **+15.02%** | **63.2%** | 30.7% | LOSS | -15.0% |
| 89 | [`MASON.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/MASON.NS.csv) | Mason Infratech Limited | 2024-07-08 | ₹117.70 | ₹122.29 | **+3.90%** | **24.4%** | 39.4% | LOSS | -3.9% |
| 90 | [`SYLVANPLY.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SYLVANPLY.NS.csv) | Sylvan Plyboard (India) Limited | 2024-07-08 | ₹77.50 | ₹94.10 | **+21.42%** | **98.8%** | 0.0% | LOSS | -15.0% |
| 91 | [`NEPHROCARE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/NEPHROCARE.NS.csv) | Nephro Care India Limited | 2024-07-08 | ₹188.50 | ₹229.00 | **+21.49%** | **100.0%** | 0.0% | LOSS | -8.0% |
| 92 | [`GGBL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/GGBL.NS.csv) | Ganesh Green Bharat Limited | 2024-07-15 | ₹397.31 | ₹459.85 | **+15.74%** | **100.0%** | 0.0% | LOSS | -12.9% |
| 93 | [`EFFWA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/EFFWA.NS.csv) | Effwa Infra & Research Limited | 2024-07-15 | ₹171.22 | ₹198.14 | **+15.72%** | **100.0%** | 0.0% | **WIN** | +24.3% |
| 94 | [`SRM.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SRM.NS.csv) | SRM Contractors Limited | 2024-07-22 | ₹212.00 | ₹248.30 | **+17.12%** | **71.9%** | 24.6% | **WIN** | +26.2% |
| 95 | [`SAHAJSOLAR.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SAHAJSOLAR.NS.csv) | Sahaj Solar Limited | 2024-07-22 | ₹376.66 | ₹457.73 | **+21.52%** | **100.0%** | 0.0% | LOSS | -6.2% |
| 96 | [`BANSALWIRE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/BANSALWIRE.NS.csv) | Bansal Wire Industries Limited | 2024-07-29 | ₹362.70 | ₹375.55 | **+3.54%** | **35.8%** | 29.1% | LOSS | -4.2% |
| 97 | [`VVIPIL.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/VVIPIL.BO.csv) | VVIP Infratech Limited | 2024-08-05 | ₹204.00 | ₹233.50 | **+14.46%** | **97.4%** | 2.6% | LOSS | -15.0% |
| 98 | [`AKUMS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AKUMS.NS.csv) | Akums Drugs and Pharmaceuticals Limited | 2024-08-12 | ₹797.98 | ₹1,061.63 | **+33.04%** | **98.4%** | 0.0% | LOSS | -15.0% |
| 99 | [`OLAELEC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/OLAELEC.NS.csv) | Ola Electric Mobility Limited | 2024-08-12 | ₹97.00 | ₹133.08 | **+37.20%** | **94.8%** | 0.0% | LOSS | -15.0% |
| 100 | [`AFCOM.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AFCOM.BO.csv) | Afcom Holdings Limited | 2024-08-12 | ₹226.20 | ₹261.80 | **+15.74%** | **77.0%** | 0.0% | **WIN** | +179.6% |
| 101 | [`ACLD.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ACLD.BO.csv) | Aelea Commodities Limited | 2024-08-19 | ₹180.00 | ₹237.00 | **+31.67%** | **72.2%** | 15.2% | LOSS | -15.0% |
| 102 | [`SANSTAR.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SANSTAR.NS.csv) | Sanstar Limited | 2024-08-19 | ₹113.11 | ₹133.94 | **+18.42%** | **67.4%** | 32.6% | LOSS | -15.0% |
| 103 | [`KRONOX.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/KRONOX.NS.csv) | Kronox Lab Sciences Limited | 2024-08-26 | ₹155.09 | ₹178.86 | **+15.33%** | **71.4%** | 26.9% | LOSS | -14.2% |
| 104 | [`ABDL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ABDL.NS.csv) | Allied Blenders and Distillers Limited | 2024-08-26 | ₹325.84 | ₹353.37 | **+8.45%** | **67.0%** | 11.7% | LOSS | -13.1% |
| 105 | [`EMCURE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/EMCURE.NS.csv) | Emcure Pharmaceuticals Limited | 2024-09-23 | ₹1,445.20 | ₹1,450.42 | **+0.36%** | **6.7%** | 30.5% | LOSS | -3.7% |
| 106 | [`GALAPREC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/GALAPREC.NS.csv) | Gala Precision Engineering Limited | 2024-09-23 | ₹735.00 | ₹828.45 | **+12.71%** | **64.5%** | 28.7% | LOSS | -12.2% |
| 107 | [`INTERARCH.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/INTERARCH.NS.csv) | Interarch Building Products Limited | 2024-09-23 | ₹1,314.13 | ₹1,383.29 | **+5.26%** | **31.1%** | 24.5% | **WIN** | +45.7% |
| 108 | [`DIFFNKG.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/DIFFNKG.BO.csv) | Diffusion Engineers Limited | 2024-10-07 | ₹205.44 | ₹249.61 | **+21.50%** | **100.0%** | 0.0% | **WIN** | +17.7% |
| 109 | [`INDGN.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/INDGN.NS.csv) | Indegene Limited | 2024-10-07 | ₹681.71 | ₹683.25 | **+0.23%** | **2.5%** | 14.0% | LOSS | -7.2% |
| 110 | [`MANBA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/MANBA.NS.csv) | Manba Finance Limited | 2024-10-14 | ₹143.39 | ₹162.63 | **+13.42%** | **67.8%** | 23.5% | LOSS | -12.3% |
| 111 | [`RBS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/RBS.NS.csv) | Ramdevbaba Solvent Limited | 2024-10-28 | ₹114.10 | ₹132.00 | **+15.69%** | **81.5%** | 13.7% | LOSS | -14.4% |
| 112 | [`KRN.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/KRN.NS.csv) | KRN Heat Exchanger and Refrigeration Limited | 2024-11-04 | ₹466.90 | ₹588.05 | **+25.95%** | **63.5%** | 25.5% | **WIN** | +25.7% |
| 113 | [`ORIENTTECH.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ORIENTTECH.NS.csv) | Orient Technologies Limited | 2024-11-04 | ₹289.73 | ₹351.76 | **+21.41%** | **64.9%** | 24.2% | **WIN** | +12.2% |
| 114 | [`PREMIERENE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/PREMIERENE.NS.csv) | Premier Energies Limited | 2024-11-25 | ₹1,084.85 | ₹1,220.53 | **+12.51%** | **71.6%** | 10.0% | LOSS | -14.8% |
| 115 | [`TOLINS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/TOLINS.NS.csv) | Tolins Tyres Limited | 2024-12-02 | ₹220.00 | ₹246.35 | **+11.98%** | **56.1%** | 27.4% | LOSS | -14.7% |
| 116 | [`ARKADE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ARKADE.NS.csv) | Arkade Developers Limited | 2025-06-02 | ₹183.63 | ₹195.34 | **+6.38%** | **72.7%** | 11.2% | LOSS | -8.9% |
| 117 | [`IXIGO.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/IXIGO.NS.csv) | Le Travenues Technology Limited | 2025-07-14 | ₹175.50 | ₹217.14 | **+23.73%** | **75.0%** | 16.4% | **WIN** | +10.8% |
| 118 | [`PCCL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/PCCL.NS.csv) | Petro Carbon and Chemicals Limited | 2026-08-24 | ₹350.10 | ₹391.90 | **+11.94%** | **83.6%** | 2.2% | **WIN** | +5.0% |