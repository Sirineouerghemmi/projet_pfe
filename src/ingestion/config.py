import os

# Chemins
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
INPUT_DIR = os.path.join(BASE_DIR, "data", "input")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "output")

# Paramètres OCR pour Docling
OCR_LANG = ["fra", "eng"]   # Liste de langues          # français + anglais
USE_OCR = True                # Forcer l'OCR même pour les PDF textuels

# Paramètres pour les tableurs (Excel/CSV) – coordonnées fictives
CELL_WIDTH = 100
CELL_HEIGHT = 30
MARGIN_TOP = 50
MARGIN_LEFT = 50