"""
Bank CSV parser to extract debit transactions.
"""
import csv
import io
import re
from typing import List, Dict, Any

CATEGORY_MAP = {
    'swiggy': 'food-dining',
    'zomato': 'food-dining',
    'mcdonalds': 'food-dining',
    'uber': 'transport',
    'ola': 'transport',
    'rapido': 'transport',
    'amazon': 'shopping',
    'flipkart': 'shopping',
    'myntra': 'shopping',
    'jio': 'recharges-bills',
    'airtel': 'recharges-bills',
    'electricity': 'utilities',
    'netflix': 'subscriptions',
    'spotify': 'subscriptions'
}

def _auto_categorize(description: str) -> str:
    desc_lower = description.lower()
    for keyword, cat in CATEGORY_MAP.items():
        if keyword in desc_lower:
            return cat
    return 'others'

def parse_bank_csv(csv_content: bytes) -> List[Dict[str, Any]]:
    content_str = csv_content.decode('utf-8', errors='replace')
    reader = csv.reader(io.StringIO(content_str))
    
    headers = []
    data_rows = []
    for row in reader:
        if not row:
            continue
        if not headers and any(kw in str(row).lower() for kw in ['date', 'txn date', 'transaction date']):
            headers = [h.strip().lower() for h in row]
        elif headers:
            data_rows.append(row)
            
    if not headers:
        return []

    bank_format = 'generic'
    if 'txn date' in headers and 'description' in headers and 'debit' in headers:
        bank_format = 'sbi'
    elif 'narration' in headers and 'withdrawal amt' in headers:
        bank_format = 'hdfc'
    elif 'transaction remarks' in headers and 'withdrawal' in headers:
        bank_format = 'icici'

    transactions = []
    
    for row in data_rows:
        if len(row) < len(headers):
            continue
        
        row_dict = dict(zip(headers, row))
        date = ""
        amount = 0.0
        desc = ""
        
        try:
            if bank_format == 'sbi':
                if not row_dict.get('debit', '').strip():
                    continue
                date = row_dict.get('txn date', '')
                amount = float(row_dict.get('debit', '0').replace(',', ''))
                desc = row_dict.get('description', '')
                
            elif bank_format == 'hdfc':
                if not row_dict.get('withdrawal amt', '').strip():
                    continue
                date = row_dict.get('date', '')
                amount = float(row_dict.get('withdrawal amt', '0').replace(',', ''))
                desc = row_dict.get('narration', '')
                
            elif bank_format == 'icici':
                if not row_dict.get('withdrawal', '').strip() or row_dict.get('withdrawal', '0.0') == '0.0':
                    continue
                date = row_dict.get('transaction date', '')
                amount = float(row_dict.get('withdrawal', '0').replace(',', ''))
                desc = row_dict.get('transaction remarks', '')
                
            else: # generic
                debit_val = row_dict.get('debit', '').strip()
                if not debit_val:
                    continue
                date = row_dict.get('date', '')
                amount = float(debit_val.replace(',', ''))
                desc = row_dict.get('description', row_dict.get('narration', ''))
                
            if amount > 0:
                transactions.append({
                    "Date": date,
                    "Amount": amount,
                    "Payee": desc[:50],
                    "Category": _auto_categorize(desc),
                    "Note": "Imported from CSV"
                })
        except Exception as e:
            continue
            
    return transactions
