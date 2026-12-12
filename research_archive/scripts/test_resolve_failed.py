import yfinance as yf
import json
import urllib.request
import urllib.parse

def search_symbol(query):
    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={urllib.parse.quote(query)}&quotesCount=10"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode())
            quotes = data.get('quotes', [])
            return [(q.get('symbol'), q.get('shortname')) for q in quotes if q.get('symbol', '').endswith(('.NS', '.BO'))]
    except Exception as e:
        return []

queries = [
    "Yash Optics", "Teerth Gopicon", "Energy-Mission", "Premier Roadlines", 
    "Indian Emulsifiers", "Quest Laboratories", "TBI Corn", "Shivalic Power",
    "Sylvan Plyboard", "Petro Carbon", "Dhansa", "Ganesh Green", "Kataria Industries",
    "RNFI", "Chetana Education", "Aprameya", "Trom Industries", "Esprit Stones",
    "Sathlokhar", "Ashapura Logistics", "Utssav CZ", "Aesthetik", "Positron Energy",
    "Sunlite Recycling", "Forcas Studio", "Jay Bee", "Indian Phosphate", "Aeron Composite",
    "Paramatrix", "Jeyyam Global", "Namo eWaste", "Shree Tirupati", "My Mudra",
    "Vision Infra", "Innomet", "Envirotech Systems", "Pelatro", "OSEL Devices",
    "Paramount Speciality", "Phoenix Overseas", "S D Retail", "Rappid Valves",
    "Unilex Colours", "TechEra", "Sahasra Electronic", "Western Carriers"
]

for q in queries:
    res = search_symbol(q)
    print(f"Query: {q} -> {res[:3]}")
