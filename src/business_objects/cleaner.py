# src/business_objects/cleaner.py

import re

def parse_amount(s: str) -> float:
    """Convertit une chaîne en nombre (gère les parenthèses pour les négatifs)."""
    if not s or s.strip() == '' or s.strip() == '-':
        return 0.0
    s = s.replace(',', '').replace(' ', '')
    match = re.match(r'\(?([\d.]+)\)?', s)
    if match:
        val = float(match.group(1))
        if '(' in s:
            val = -val
        return val
    return 0.0

def try_parse_number(s: str):
    """Essaie de convertir en nombre, retourne la chaîne sinon."""
    try:
        return float(s.replace(',', ''))
    except:
        return s