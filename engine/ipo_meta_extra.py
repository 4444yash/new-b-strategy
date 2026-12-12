"""Second pass over the cached Chittorgarh pages + NSE JSON: extract the embedded record fields
(listing-day close, lead managers, registrar, site recommendation, ratings, P/B, ROCE, applications...).
No network access. Output: data/ipo_meta/ipo_meta_extra.csv
"""
import json, os, re
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'chittorgarh')
NSE_RAW = os.path.join(ROOT, 'data', 'raw', 'nse_ipo')

STR = ['company_name', 'offer_type', 'lead_managers', 'comp_name', 'registrar_name', 'recommendation', 'state',
       'issue_close_date', 'il_ipo_listing_date', 'il_bse_listing_in_group']
NUM = ['issue_price_lower', 'issue_price_upper', 'issue_price_final', 'listing_day_closing_price', 'cm_rating',
       'sm_rate', 'sm_rate_count', 'starrating_count', 'price_to_book_value', 'kpi_roce', 'kpi_ronw',
       'discount_employee', 'discount_retail', 'no_of_applications', 'market_lot_size', 'lead_manager_left_id']


def first(t, k):
    m = re.search(r'"' + k + r'":("([^"]*)"|-?[0-9.]+|null)', t)
    if not m:
        return None
    return m.group(2) if m.group(2) is not None else (None if m.group(1) == 'null' else m.group(1))


def tofloat(v):
    if v is None:
        return None
    m = re.search(r'-?[\d,]*\.?\d+', str(v))
    return float(m.group(0).replace(',', '')) if m else None


def main():
    meta = pd.read_csv(os.path.join(ROOT, 'data', 'ipo_meta', 'ipo_meta.csv'))
    nse = pd.read_csv(os.path.join(ROOT, 'data', 'ipo_meta', 'nse_subscription.csv'))
    rows = []
    for r in meta.itertuples():
        d = dict(symbol=r.symbol)
        if isinstance(r.url, str) and r.url:
            fn = os.path.join(RAW, re.sub(r'[^A-Za-z0-9]+', '_', r.url.split('.com/')[-1]).strip('_') + '.html')
            if os.path.exists(fn):
                t = open(fn, encoding='utf-8').read().replace('\\"', '"')
                for k in STR:
                    d[k] = first(t, k)
                for k in NUM:
                    d[k] = tofloat(first(t, k))
        n = nse[nse.symbol == r.symbol]
        used = n.nse_symbol_used.iloc[0] if len(n) and isinstance(n.nse_symbol_used.iloc[0], str) else r.symbol.split('.')[0]
        jf = os.path.join(NSE_RAW, used + '.json')
        if os.path.exists(jf):
            try:
                j = json.load(open(jf, encoding='utf-8'))
                d['industry'] = (j.get('metaInfo') or {}).get('industry')
            except Exception:
                pass
        rows.append(d)
    df = pd.DataFrame(rows)
    df['n_lead_managers'] = df.lead_managers.fillna('').map(lambda s: len([x for x in s.split(',') if x.strip()]) or None)
    df['listing_gain'] = df.listing_day_closing_price / df.issue_price_final - 1
    df['band_width'] = df.issue_price_upper / df.issue_price_lower - 1
    df['emp_discount_pct'] = df.discount_employee / df.issue_price_final
    try:
        df['days_close_to_list'] = (pd.to_datetime(df.il_ipo_listing_date, errors='coerce') -
                                    pd.to_datetime(df.issue_close_date, errors='coerce')).dt.days
    except Exception:
        pass
    df.to_csv(os.path.join(ROOT, 'data', 'ipo_meta', 'ipo_meta_extra.csv'), index=False)
    print(df.notna().mean().round(2).to_string())
    print(df.recommendation.value_counts(dropna=False).head(8).to_string())
    print(df.comp_name.value_counts().head(10).to_string())


if __name__ == '__main__':
    main()
