# True Range (TR) of Breakout Candles Across All 118 Trades

> [!NOTE]
> **True Range Definition**: 
> $$TR = \max(\text{High}_t - \text{Low}_t, |\text{High}_t - \text{Close}_{t-1}|, |\text{Low}_t - \text{Close}_{t-1}|)$$
> **True Range % ($TR\%$)**: 
> $$TR\% = \frac{TR}{\text{Close}_{t-1}} \times 100$$
> The **Breakout Candle** is the weekly signal candle that closed above the IPO Opening Week High, immediately preceding Monday morning market entry.

---

### Summary Findings
- **Average True Range %**: **23.79%** (Median: **21.52%**)
- **Min True Range %**: **4.25%** (`INM.NS`)
- **Max True Range %**: **73.78%** (`OWAIS.NS`)
- **Winners (N=40)**: Average TR% = **24.92%** (Median: **22.62%**)
- **Losers (N=78)**: Average TR% = **23.20%** (Median: **21.35%**)

#### TR% Performance by Range Tier:
- **Tight Breakout Candle ($TR\% < 10\%$)**: 10 trades | **10.0% Win Rate** (1W / 9L) | Net PnL: -5.0%
- **Moderate Breakout Candle ($10\% \le TR\% < 20\%$)**: 38 trades | **36.8% Win Rate** (14W / 24L) | Net PnL: **+1,109.7%**
- **Wide Breakout Candle ($20\% \le TR\% < 30\%$)**: 46 trades | **37.0% Win Rate** (17W / 29L) | Net PnL: **+998.6%**
- **Mega Range Breakout Candle ($TR\% \ge 30\%$)**: 24 trades | **33.3% Win Rate** (8W / 16L) | Net PnL: **+189.6%**

---

### Full Table of All 118 Breakout Candles

| # | Symbol | Company Name | Breakout Week | Low (₹) | High (₹) | Close (₹) | True Range (₹) | True Range % | Outcome | Realized PnL |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | [`ACCENTMIC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ACCENTMIC.NS.csv) | Accent Microcell | 2024-01-01 | ₹283.38 | ₹360.66 | ₹330.59 | ₹77.28 | **26.68%** | LOSS | -14.4% |
| 2 | [`ALPEXSOLAR.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ALPEXSOLAR.NS.csv) | Alpex Solar | 2024-02-19 | ₹361.80 | ₹419.75 | ₹382.90 | ₹57.95 | **15.98%** | LOSS | -6.3% |
| 3 | [`AMIC.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AMIC.BO.csv) | Amic Forging | 2023-12-11 | ₹290.90 | ₹353.45 | ₹353.45 | ₹76.40 | **27.58%** | **WIN** | +246.5% |
| 4 | [`APS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/APS.NS.csv) | Australian Premium Solar | 2024-01-22 | ₹154.32 | ₹187.51 | ₹187.51 | ₹33.19 | **21.51%** | **WIN** | +15.0% |
| 5 | [`ASKAUTOLTD.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ASKAUTOLTD.NS.csv) | ASK Automotive | 2024-06-10 | ₹308.43 | ₹355.21 | ₹346.09 | ₹46.78 | **15.02%** | **WIN** | +4.3% |
| 6 | [`ATMASTCO.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ATMASTCO.NS.csv) | Atmastco | 2024-02-26 | ₹100.30 | ₹121.85 | ₹121.85 | ₹26.30 | **27.52%** | **WIN** | +87.7% |
| 7 | [`AVPINFRA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AVPINFRA.NS.csv) | AVP Infracon | 2024-04-01 | ₹73.00 | ₹86.50 | ₹81.50 | ₹13.50 | **17.42%** | LOSS | -11.1% |
| 8 | [`AZAD.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AZAD.NS.csv) | Azad Engineering | 2024-01-29 | ₹681.05 | ₹1,013.40 | ₹945.40 | ₹337.25 | **49.88%** | **WIN** | +71.2% |
| 9 | [`CELLO.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/CELLO.NS.csv) | Cello World | 2024-01-01 | ₹778.57 | ₹874.44 | ₹849.95 | ₹95.88 | **12.28%** | LOSS | -8.5% |
| 10 | [`DOMS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/DOMS.NS.csv) | DOMS Industries | 2024-01-08 | ₹1,304.09 | ₹1,562.11 | ₹1,515.59 | ₹258.03 | **19.59%** | **WIN** | +48.7% |
| 11 | [`EFORCE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/EFORCE.NS.csv) | Electro Force | 2024-01-08 | ₹113.10 | ₹142.00 | ₹125.75 | ₹28.90 | **24.29%** | LOSS | -10.1% |
| 12 | [`ENTERO.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ENTERO.NS.csv) | Entero Healthcare Solutions | 2024-08-19 | ₹1,258.95 | ₹1,325.95 | ₹1,288.85 | ₹87.10 | **7.03%** | LOSS | -2.4% |
| 13 | [`EPACK.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/EPACK.NS.csv) | Epack Durable | 2024-06-24 | ₹224.41 | ₹255.31 | ₹243.74 | ₹30.90 | **13.70%** | **WIN** | +96.9% |
| 14 | [`ESCONET.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ESCONET.NS.csv) | Esconet Technologies | 2024-07-01 | ₹286.05 | ₹362.85 | ₹362.85 | ₹78.45 | **27.58%** | LOSS | -17.6% |
| 15 | [`EXICOM.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/EXICOM.NS.csv) | Exicom Tele-Systems | 2024-04-15 | ₹226.10 | ₹308.65 | ₹291.80 | ₹82.55 | **34.13%** | **WIN** | +20.6% |
| 16 | [`FEDFINA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/FEDFINA.NS.csv) | Fedbank Financial Services | 2025-09-29 | ₹144.05 | ₹157.25 | ₹154.99 | ₹13.20 | **8.88%** | LOSS | -8.0% |
| 17 | [`GOPAL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/GOPAL.NS.csv) | Gopal Snacks | 2024-09-23 | ₹366.03 | ₹438.39 | ₹418.25 | ₹72.36 | **19.06%** | LOSS | -12.2% |
| 18 | [`HAPPYFORGE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/HAPPYFORGE.NS.csv) | Happy Forgings | 2024-05-27 | ₹1,071.51 | ₹1,129.79 | ₹1,106.05 | ₹64.02 | **6.01%** | LOSS | -5.1% |
| 19 | [`HONASA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/HONASA.NS.csv) | Honasa Consumer | 2023-11-20 | ₹329.15 | ₹483.14 | ₹472.16 | ₹153.99 | **46.64%** | LOSS | -15.0% |
| 20 | [`IBLFL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/IBLFL.NS.csv) | IBL Finance | 2024-09-09 | ₹63.00 | ₹69.50 | ₹69.45 | ₹6.50 | **10.19%** | LOSS | -6.5% |
| 21 | [`INDIASHLTR.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/INDIASHLTR.NS.csv) | India Shelter Finance | 2024-01-29 | ₹553.53 | ₹711.58 | ₹657.46 | ₹158.05 | **27.96%** | LOSS | -15.0% |
| 22 | [`INDUSINVIT.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/INDUSINVIT.BO.csv) | Indus Infra Trust | 2024-03-18 | ₹80.37 | ₹86.10 | ₹85.84 | ₹5.72 | **7.06%** | **WIN** | +42.5% |
| 23 | [`INM.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/INM.NS.csv) | Interiors & More | 2024-04-08 | ₹282.88 | ₹290.80 | ₹284.38 | ₹11.85 | **4.25%** | LOSS | -0.7% |
| 24 | [`INNOVACAP.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/INNOVACAP.NS.csv) | Innova Captab | 2024-07-15 | ₹499.52 | ₹581.28 | ₹556.45 | ₹81.76 | **16.03%** | **WIN** | +63.8% |
| 25 | [`INOXINDIA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/INOXINDIA.NS.csv) | Inox India | 2024-02-05 | ₹898.85 | ₹1,086.42 | ₹1,012.77 | ₹187.57 | **20.74%** | LOSS | -6.2% |
| 26 | [`IREDA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/IREDA.NS.csv) | Indian Renewable Energy Development Agency | 2023-12-04 | ₹60.77 | ₹72.83 | ₹70.01 | ₹12.06 | **19.44%** | **WIN** | +115.5% |
| 27 | [`JGCHEM.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/JGCHEM.NS.csv) | J.G. Chemicals | 2024-04-01 | ₹171.59 | ₹242.02 | ₹231.56 | ₹70.43 | **41.04%** | LOSS | -15.0% |
| 28 | [`JSFB.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/JSFB.NS.csv) | Jana Small Finance Bank | 2024-02-19 | ₹428.10 | ₹482.00 | ₹458.65 | ₹62.40 | **14.87%** | LOSS | -6.6% |
| 29 | [`JUNIPER.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/JUNIPER.NS.csv) | Juniper Hotels | 2024-03-18 | ₹443.05 | ₹525.50 | ₹505.45 | ₹82.45 | **18.06%** | LOSS | -12.3% |
| 30 | [`JYOTICNC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/JYOTICNC.NS.csv) | Jyoti CNC Automation | 2024-01-29 | ₹433.55 | ₹639.90 | ₹586.10 | ₹206.35 | **46.46%** | **WIN** | +86.1% |
| 31 | [`KALYANI.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/KALYANI.BO.csv) | Kalyani Cast-Tech | 2023-11-20 | ₹291.15 | ₹353.75 | ₹353.75 | ₹76.45 | **27.57%** | **WIN** | +30.0% |
| 32 | [`KLL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/KLL.NS.csv) | Kaushalya Logistics | 2024-08-19 | ₹116.90 | ₹145.45 | ₹137.05 | ₹28.55 | **23.67%** | LOSS | -15.0% |
| 33 | [`KONSTELEC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/KONSTELEC.NS.csv) | Konstelec Engineers | 2024-02-05 | ₹223.70 | ₹271.75 | ₹257.15 | ₹48.05 | **21.48%** | LOSS | -10.5% |
| 34 | [`LGHL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/LGHL.NS.csv) | Laxmi Goldorna | 2023-10-09 | ₹44.79 | ₹51.25 | ₹51.25 | ₹6.46 | **14.42%** | **WIN** | +115.5% |
| 35 | [`MEDIASSIST.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/MEDIASSIST.NS.csv) | Medi Assist Healthcare Services | 2024-04-01 | ₹479.77 | ₹557.11 | ₹549.75 | ₹77.34 | **15.49%** | LOSS | -12.3% |
| 36 | [`MEGATHERM.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/MEGATHERM.NS.csv) | Megatherm Induction | 2024-02-12 | ₹260.00 | ₹298.50 | ₹298.50 | ₹45.90 | **18.17%** | LOSS | -14.4% |
| 37 | [`MOTISONS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/MOTISONS.NS.csv) | Motisons Jewellers | 2024-01-01 | ₹9.51 | ₹12.52 | ₹12.52 | ₹3.02 | **30.72%** | **WIN** | +15.1% |
| 38 | [`MUKKA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/MUKKA.NS.csv) | Mukka Proteins | 2024-07-15 | ₹40.81 | ₹56.56 | ₹48.48 | ₹17.27 | **43.96%** | LOSS | -15.0% |
| 39 | [`MVKAGRO.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/MVKAGRO.NS.csv) | M.V.K. Agro Food Product | 2025-05-19 | ₹85.80 | ₹92.80 | ₹92.80 | ₹8.65 | **10.28%** | **WIN** | +645.9% |
| 40 | [`NOVAAGRI.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/NOVAAGRI.NS.csv) | Nova Agritech | 2024-02-12 | ₹57.65 | ₹71.75 | ₹65.65 | ₹14.10 | **21.23%** | LOSS | -11.3% |
| 41 | [`OWAIS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/OWAIS.NS.csv) | Owais Metal and Mineral Processing | 2024-03-18 | ₹263.32 | ₹422.54 | ₹407.21 | ₹179.39 | **73.78%** | **WIN** | +184.7% |
| 42 | [`PESB.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/PESB.BO.csv) | Pune e-Stock Broking | 2024-04-22 | ₹124.50 | ₹144.32 | ₹141.78 | ₹19.92 | **16.01%** | **WIN** | +7.5% |
| 43 | [`PLATIND.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/PLATIND.NS.csv) | Platinum Industries | 2024-07-15 | ₹234.53 | ₹272.00 | ₹248.60 | ₹37.47 | **15.84%** | **WIN** | +51.5% |
| 44 | [`PRATHAM.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/PRATHAM.NS.csv) | Pratham EPC Projects | 2024-04-08 | ₹106.10 | ₹136.25 | ₹136.25 | ₹30.15 | **26.85%** | **WIN** | +110.3% |
| 45 | [`RBZJEWEL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/RBZJEWEL.NS.csv) | RBZ Jewellers | 2024-01-01 | ₹115.75 | ₹146.75 | ₹146.75 | ₹31.00 | **26.78%** | LOSS | -15.0% |
| 46 | [`RKSWAMY.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/RKSWAMY.NS.csv) | R K Swamy | 2024-04-01 | ₹263.28 | ₹300.90 | ₹290.67 | ₹37.61 | **14.22%** | LOSS | -10.7% |
| 47 | [`ROXHITECH.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ROXHITECH.NS.csv) | ROX Hi-Tech | 2023-11-20 | ₹140.10 | ₹185.49 | ₹172.15 | ₹45.40 | **31.22%** | LOSS | -15.0% |
| 48 | [`RPTECH.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/RPTECH.NS.csv) | Rashi Peripherals | 2024-07-01 | ₹318.43 | ₹417.56 | ₹401.40 | ₹99.13 | **30.61%** | LOSS | -15.0% |
| 49 | [`SADHAV.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SADHAV.NS.csv) | Sadhav Shipping | 2024-03-04 | ₹156.20 | ₹180.80 | ₹180.80 | ₹39.05 | **27.55%** | LOSS | -15.0% |
| 50 | [`SHREE.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SHREE.BO.csv) | SHREE.BO | 2024-01-22 | ₹210.00 | ₹255.20 | ₹255.20 | ₹45.20 | **21.52%** | **WIN** | +5.9% |
| 51 | [`SJLOGISTIC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SJLOGISTIC.NS.csv) | SJ Logistics | 2024-01-01 | ₹159.75 | ₹196.00 | ₹190.35 | ₹36.25 | **22.10%** | **WIN** | +196.8% |
| 52 | [`SONAMAC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SONAMAC.NS.csv) | Sona Machinery | 2024-04-22 | ₹131.95 | ₹146.00 | ₹140.90 | ₹17.30 | **13.44%** | LOSS | -7.1% |
| 53 | [`SUPREMEPWR.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SUPREMEPWR.NS.csv) | Supreme Power Equipment | 2024-01-01 | ₹98.25 | ₹131.25 | ₹131.25 | ₹33.00 | **32.07%** | LOSS | -15.0% |
| 54 | [`SURAJEST.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SURAJEST.NS.csv) | Suraj Estate Developers | 2024-01-08 | ₹337.77 | ₹362.84 | ₹355.10 | ₹25.07 | **7.13%** | LOSS | -4.9% |
| 55 | [`TRANSTEEL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/TRANSTEEL.NS.csv) | Transteel Seating | 2025-05-12 | ₹113.60 | ₹132.40 | ₹127.00 | ₹23.15 | **21.19%** | LOSS | -10.6% |
| 56 | [`WTICAB.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/WTICAB.NS.csv) | Wise Travel India | 2024-02-26 | ₹215.00 | ₹245.00 | ₹244.15 | ₹33.30 | **15.73%** | LOSS | -10.0% |
| 57 | [`ZENITHDRUG.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ZENITHDRUG.NS.csv) | Zenith Drugs | 2024-09-09 | ₹106.62 | ₹146.97 | ₹133.57 | ₹41.20 | **38.95%** | LOSS | -15.0% |
| 58 | [`KPGEL.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/KPGEL.BO.csv) | KP Green Engineering Limited | 2024-03-25 | ₹220.01 | ₹242.51 | ₹242.51 | ₹32.98 | **15.74%** | **WIN** | +106.2% |
| 59 | [`KRYSTAL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/KRYSTAL.NS.csv) | Krystal Integrated Services Limited | 2024-04-01 | ₹765.01 | ₹861.37 | ₹852.28 | ₹107.89 | **14.32%** | LOSS | -11.0% |
| 60 | [`CHATHA.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/CHATHA.BO.csv) | Chatha Foods Limited | 2024-04-01 | ₹65.73 | ₹83.92 | ₹83.92 | ₹18.19 | **24.98%** | **WIN** | +20.6% |
| 61 | [`TRUST.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/TRUST.NS.csv) | Trust Fintech Limited | 2024-04-08 | ₹164.22 | ₹190.03 | ₹190.03 | ₹33.59 | **21.47%** | LOSS | -3.9% |
| 62 | [`TAC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/TAC.NS.csv) | TAC Infosec Limited | 2024-04-15 | ₹265.55 | ₹318.80 | ₹318.80 | ₹53.25 | **19.05%** | **WIN** | +41.4% |
| 63 | [`YASHOPTICS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/YASHOPTICS.NS.csv) | Yash Optics & Lens Limited | 2024-04-15 | ₹83.11 | ₹97.60 | ₹97.60 | ₹14.49 | **16.56%** | LOSS | -15.0% |
| 64 | [`CGRAPHICS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/CGRAPHICS.NS.csv) | Creative Graphics Solutions India Limited | 2024-04-15 | ₹169.95 | ₹213.55 | ₹213.55 | ₹43.60 | **24.80%** | LOSS | -15.0% |
| 65 | [`BHARTIHEXA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/BHARTIHEXA.NS.csv) | Bharti Hexacom Limited | 2024-04-15 | ₹767.50 | ₹995.45 | ₹928.40 | ₹227.95 | **28.59%** | **WIN** | +79.7% |
| 66 | [`TGL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/TGL.NS.csv) | Teerth Gopicon Limited | 2024-04-22 | ₹151.85 | ₹184.45 | ₹184.45 | ₹39.80 | **27.51%** | **WIN** | +121.2% |
| 67 | [`DCG.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/DCG.NS.csv) | DCG Cables & Wires Limited | 2024-04-29 | ₹86.20 | ₹104.90 | ₹99.95 | ₹19.60 | **22.98%** | LOSS | -15.3% |
| 68 | [`ALUWIND.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ALUWIND.NS.csv) | Aluwind Architectural Limited | 2024-04-29 | ₹46.00 | ₹53.70 | ₹51.00 | ₹7.70 | **16.59%** | LOSS | -12.4% |
| 69 | [`GODIGIT.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/GODIGIT.NS.csv) | Go Digit General Insurance Limited | 2024-06-03 | ₹278.55 | ₹363.90 | ₹339.50 | ₹85.35 | **28.60%** | LOSS | -15.0% |
| 70 | [`TBOTEK.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/TBOTEK.NS.csv) | TBO Tek Limited | 2024-06-03 | ₹1,231.65 | ₹1,574.20 | ₹1,525.50 | ₹342.55 | **24.33%** | LOSS | -15.0% |
| 71 | [`PRLIND.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/PRLIND.NS.csv) | Premier Roadlines Limited | 2024-06-03 | ₹68.65 | ₹106.95 | ₹103.75 | ₹38.30 | **44.02%** | LOSS | -11.6% |
| 72 | [`AIMTRON.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AIMTRON.NS.csv) | Aimtron Electronics Limited | 2024-06-10 | ₹278.95 | ₹338.90 | ₹338.90 | ₹73.20 | **27.55%** | **WIN** | +44.0% |
| 73 | [`TBI.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/TBI.NS.csv) | TBI Corn Limited | 2024-06-10 | ₹212.00 | ₹265.20 | ₹265.20 | ₹57.30 | **27.56%** | LOSS | -18.1% |
| 74 | [`ZTECH.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ZTECH.NS.csv) | Z-Tech (India) Limited | 2024-06-10 | ₹121.50 | ₹147.55 | ₹147.55 | ₹31.80 | **27.47%** | **WIN** | +132.9% |
| 75 | [`BEACON.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/BEACON.NS.csv) | Beacon Trusteeship Limited | 2024-06-10 | ₹84.15 | ₹98.95 | ₹98.95 | ₹14.80 | **16.28%** | LOSS | -6.3% |
| 76 | [`AWFIS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AWFIS.NS.csv) | AWFIS Space Solutions Limited | 2024-06-10 | ₹433.25 | ₹491.80 | ₹483.35 | ₹58.55 | **13.05%** | **WIN** | +18.3% |
| 77 | [`VILAS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/VILAS.NS.csv) | Vilas Transcore Limited | 2024-06-10 | ₹242.00 | ₹296.70 | ₹296.15 | ₹55.75 | **23.14%** | **WIN** | +39.7% |
| 78 | [`AADHARHFC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AADHARHFC.NS.csv) | Aadhar Housing Finance Limited | 2024-06-10 | ₹365.00 | ₹431.85 | ₹420.15 | ₹66.85 | **18.26%** | LOSS | -13.1% |
| 79 | [`EMMIL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/EMMIL.NS.csv) | Energy-Mission Machineries (India) Limited | 2024-06-10 | ₹308.00 | ₹410.40 | ₹409.85 | ₹102.40 | **31.57%** | LOSS | -15.0% |
| 80 | [`STAL.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/STAL.BO.csv) | Storage Technologies & Automation Limited | 2024-06-10 | ₹134.07 | ₹194.45 | ₹172.73 | ₹65.31 | **50.58%** | LOSS | -15.0% |
| 81 | [`JNKINDIA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/JNKINDIA.NS.csv) | JNK India Limited | 2024-06-17 | ₹678.55 | ₹878.12 | ₹859.51 | ₹199.57 | **29.41%** | LOSS | -16.1% |
| 82 | [`K2INFRA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/K2INFRA.NS.csv) | K2 Infragen Limited | 2024-06-17 | ₹150.00 | ₹239.90 | ₹239.90 | ₹89.90 | **59.93%** | LOSS | -15.0% |
| 83 | [`ABSMARINE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ABSMARINE.NS.csv) | ABS Marine Services Limited | 2024-06-24 | ₹285.00 | ₹396.00 | ₹362.00 | ₹111.00 | **38.79%** | LOSS | -15.0% |
| 84 | [`GEMENVIRO.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/GEMENVIRO.BO.csv) | Gem Enviro Management Limited | 2024-07-01 | ₹170.75 | ₹207.43 | ₹207.43 | ₹44.77 | **27.52%** | LOSS | -15.0% |
| 85 | [`DFPL.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/DFPL.BO.csv) | Dindigul Farm Product Limited | 2024-07-01 | ₹107.50 | ₹144.20 | ₹144.20 | ₹36.70 | **32.45%** | LOSS | -15.0% |
| 86 | [`GPECO.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/GPECO.NS.csv) | GP Eco Solutions India Limited | 2024-07-08 | ₹360.00 | ₹440.40 | ₹440.40 | ₹80.40 | **19.40%** | LOSS | -15.3% |
| 87 | [`DEEDEV.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/DEEDEV.NS.csv) | DEE Development Engineers Limited | 2024-07-08 | ₹357.46 | ₹393.10 | ₹379.72 | ₹35.64 | **9.83%** | LOSS | -6.5% |
| 88 | [`STANLEY.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/STANLEY.NS.csv) | Stanley Lifestyles Limited | 2024-07-08 | ₹505.50 | ₹627.50 | ₹590.05 | ₹140.35 | **28.81%** | LOSS | -15.0% |
| 89 | [`MASON.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/MASON.NS.csv) | Mason Infratech Limited | 2024-07-08 | ₹110.90 | ₹129.69 | ₹122.29 | ₹18.78 | **16.76%** | LOSS | -3.9% |
| 90 | [`SYLVANPLY.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SYLVANPLY.NS.csv) | Sylvan Plyboard (India) Limited | 2024-07-08 | ₹77.30 | ₹94.10 | ₹94.10 | ₹20.25 | **27.42%** | LOSS | -15.0% |
| 91 | [`NEPHROCARE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/NEPHROCARE.NS.csv) | Nephro Care India Limited | 2024-07-08 | ₹188.50 | ₹229.00 | ₹229.00 | ₹49.45 | **27.54%** | LOSS | -8.0% |
| 92 | [`GGBL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/GGBL.NS.csv) | Ganesh Green Bharat Limited | 2024-07-15 | ₹397.31 | ₹459.85 | ₹459.85 | ₹81.46 | **21.53%** | LOSS | -12.9% |
| 93 | [`EFFWA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/EFFWA.NS.csv) | Effwa Infra & Research Limited | 2024-07-15 | ₹171.22 | ₹198.14 | ₹198.14 | ₹35.05 | **21.49%** | **WIN** | +24.3% |
| 94 | [`SRM.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SRM.NS.csv) | SRM Contractors Limited | 2024-07-22 | ₹210.25 | ₹260.73 | ₹248.30 | ₹50.48 | **23.63%** | **WIN** | +26.2% |
| 95 | [`SAHAJSOLAR.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SAHAJSOLAR.NS.csv) | Sahaj Solar Limited | 2024-07-22 | ₹376.66 | ₹457.73 | ₹457.73 | ₹99.00 | **27.60%** | LOSS | -6.2% |
| 96 | [`BANSALWIRE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/BANSALWIRE.NS.csv) | Bansal Wire Industries Limited | 2024-07-29 | ₹350.10 | ₹386.00 | ₹375.55 | ₹35.90 | **10.05%** | LOSS | -4.2% |
| 97 | [`VVIPIL.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/VVIPIL.BO.csv) | VVIP Infratech Limited | 2024-08-05 | ₹204.00 | ₹234.30 | ₹233.50 | ₹30.30 | **14.11%** | LOSS | -15.0% |
| 98 | [`AKUMS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AKUMS.NS.csv) | Akums Drugs and Pharmaceuticals Limited | 2024-08-12 | ₹793.80 | ₹1,061.63 | ₹1,061.63 | ₹267.83 | **33.51%** | LOSS | -15.0% |
| 99 | [`OLAELEC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/OLAELEC.NS.csv) | Ola Electric Mobility Limited | 2024-08-12 | ₹95.00 | ₹133.08 | ₹133.08 | ₹41.88 | **45.92%** | LOSS | -15.0% |
| 100 | [`AFCOM.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/AFCOM.BO.csv) | Afcom Holdings Limited | 2024-08-12 | ₹215.55 | ₹261.80 | ₹261.80 | ₹46.35 | **21.51%** | **WIN** | +179.6% |
| 101 | [`ACLD.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ACLD.BO.csv) | Aelea Commodities Limited | 2024-08-19 | ₹170.00 | ₹249.00 | ₹237.00 | ₹79.00 | **43.56%** | LOSS | -15.0% |
| 102 | [`SANSTAR.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/SANSTAR.NS.csv) | Sanstar Limited | 2024-08-19 | ₹113.11 | ₹144.00 | ₹133.94 | ₹31.59 | **28.10%** | LOSS | -15.0% |
| 103 | [`KRONOX.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/KRONOX.NS.csv) | Kronox Lab Sciences Limited | 2024-08-26 | ₹154.50 | ₹187.81 | ₹178.86 | ₹33.97 | **22.08%** | LOSS | -14.2% |
| 104 | [`ABDL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ABDL.NS.csv) | Allied Blenders and Distillers Limited | 2024-08-26 | ₹317.09 | ₹358.19 | ₹353.37 | ₹41.10 | **12.65%** | LOSS | -13.1% |
| 105 | [`EMCURE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/EMCURE.NS.csv) | Emcure Pharmaceuticals Limited | 2024-09-23 | ₹1,396.44 | ₹1,474.08 | ₹1,450.42 | ₹77.64 | **5.38%** | LOSS | -3.7% |
| 106 | [`GALAPREC.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/GALAPREC.NS.csv) | Gala Precision Engineering Limited | 2024-09-23 | ₹725.00 | ₹870.00 | ₹828.45 | ₹145.20 | **20.03%** | LOSS | -12.2% |
| 107 | [`INTERARCH.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/INTERARCH.NS.csv) | Interarch Building Products Limited | 2024-09-23 | ₹1,215.61 | ₹1,437.65 | ₹1,383.29 | ₹222.04 | **17.02%** | **WIN** | +45.7% |
| 108 | [`DIFFNKG.BO`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/DIFFNKG.BO.csv) | Diffusion Engineers Limited | 2024-10-07 | ₹205.44 | ₹249.61 | ₹249.61 | ₹53.94 | **27.57%** | **WIN** | +17.7% |
| 109 | [`INDGN.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/INDGN.NS.csv) | Indegene Limited | 2024-10-07 | ₹629.22 | ₹692.03 | ₹683.25 | ₹62.81 | **9.23%** | LOSS | -7.2% |
| 110 | [`MANBA.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/MANBA.NS.csv) | Manba Finance Limited | 2024-10-14 | ₹140.93 | ₹169.31 | ₹162.63 | ₹29.63 | **21.22%** | LOSS | -12.3% |
| 111 | [`RBS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/RBS.NS.csv) | Ramdevbaba Solvent Limited | 2024-10-28 | ₹113.05 | ₹135.00 | ₹132.00 | ₹22.10 | **19.57%** | LOSS | -14.4% |
| 112 | [`KRN.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/KRN.NS.csv) | KRN Heat Exchanger and Refrigeration Limited | 2024-11-04 | ₹446.00 | ₹636.75 | ₹588.05 | ₹190.75 | **40.77%** | **WIN** | +25.7% |
| 113 | [`ORIENTTECH.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ORIENTTECH.NS.csv) | Orient Technologies Limited | 2024-11-04 | ₹279.36 | ₹374.90 | ₹351.76 | ₹96.76 | **34.79%** | **WIN** | +12.2% |
| 114 | [`PREMIERENE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/PREMIERENE.NS.csv) | Premier Energies Limited | 2024-11-25 | ₹1,050.12 | ₹1,239.55 | ₹1,220.53 | ₹189.43 | **17.88%** | LOSS | -14.8% |
| 115 | [`TOLINS.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/TOLINS.NS.csv) | Tolins Tyres Limited | 2024-12-02 | ₹212.21 | ₹259.20 | ₹246.35 | ₹46.99 | **21.16%** | LOSS | -14.7% |
| 116 | [`ARKADE.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/ARKADE.NS.csv) | Arkade Developers Limited | 2025-06-02 | ₹181.04 | ₹197.15 | ₹195.34 | ₹16.10 | **8.77%** | LOSS | -8.9% |
| 117 | [`IXIGO.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/IXIGO.NS.csv) | Le Travenues Technology Limited | 2025-07-14 | ₹170.72 | ₹226.24 | ₹217.14 | ₹55.52 | **31.77%** | **WIN** | +10.8% |
| 118 | [`PCCL.NS`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/PCCL.NS.csv) | Petro Carbon and Chemicals Limited | 2026-08-24 | ₹343.00 | ₹393.00 | ₹391.90 | ₹50.00 | **14.28%** | **WIN** | +5.0% |
