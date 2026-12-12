import pandas as pd
import numpy as np

# Load the audit ledger of 118 trades
df = pd.read_csv("new_strategy/ladder_vs_base_full_audit.csv")

# Known SME list from NSE EMERGE & BSE SME
sme_symbols = {
    # IS / Dev SMEs
    'ACCENTMIC.NS', 'ALPEXSOLAR.NS', 'AMIC.BO', 'APS.NS', 'ATMASTCO.NS', 'AVPINFRA.NS',
    'EFORCE.NS', 'ESCONET.NS', 'IBLFL.NS', 'INM.NS', 'KALYANI.BO', 'KLL.NS',
    'KONSTELEC.NS', 'LGHL.NS', 'MEGATHERM.NS', 'MVKAGRO.NS', 'OWAIS.NS', 'PESB.BO',
    'PRATHAM.NS', 'ROXHITECH.NS', 'SADHAV.NS', 'SHREE.BO', 'SJLOGISTIC.NS', 'SONAMAC.NS',
    'SUPREMEPWR.NS', 'TRANSTEEL.NS', 'WTICAB.NS', 'ZENITHDRUG.NS',
    # OOS SMEs
    'KPGEL.BO', 'CHATHA.BO', 'TRUST.NS', 'TAC.NS', 'YASHOPTICS.NS', 'CGRAPHICS.NS',
    'TGL.NS', 'DCG.NS', 'ALUWIND.NS', 'PRLIND.NS', 'AIMTRON.NS', 'TBI.NS',
    'ZTECH.NS', 'BEACON.NS', 'VILAS.NS', 'EMMIL.NS', 'STAL.BO', 'K2INFRA.NS',
    'ABSMARINE.NS', 'GEMENVIRO.BO', 'DFPL.BO', 'GPECO.NS', 'MASON.NS', 'SYLVANPLY.NS',
    'NEPHROCARE.NS', 'GGBL.NS', 'EFFWA.NS', 'SAHAJSOLAR.NS', 'VVIPIL.BO', 'AFCOM.BO',
    'ACLD.BO', 'RBS.NS', 'PCCL.NS'
}

df['is_sme'] = df['symbol'].isin(sme_symbols)
df['segment'] = np.where(df['is_sme'], 'SME', 'Mainboard')

print(f"Total trades: {len(df)}")
print(f"SME trades: {len(df[df['is_sme']])}")
print(f"Mainboard trades: {len(df[~df['is_sme']])}")
print()

# Check dataset distribution (IS vs OOS)
is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")
is_syms = set(is_df['symbol'])
df['dataset'] = np.where(df['symbol'].isin(is_syms), 'Dev (IS)', 'OOS')

print(pd.crosstab(df['segment'], df['dataset'], margins=True))
print()

# Save Mainboard trades
mb_df = df[~df['is_sme']].copy().reset_index(drop=True)
mb_df.to_csv("new_strategy/mainboard_trades_audit.csv", index=False)
print(f"Saved {len(mb_df)} Mainboard trades to new_strategy/mainboard_trades_audit.csv")

