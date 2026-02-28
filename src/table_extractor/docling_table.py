# src/table_extractor/docling_table.py

from typing import Dict, List, Any, Optional
from src.alignment.header_normalizer import normalize_header

class DoclingTableExtractor:
    """
    Extrait les données structurées d'un tableau Docling.
    Suppose que la première ligne de la grille contient les en-têtes.
    """

    def __init__(self, docling_data: Dict[str, Any]):
        self.data = docling_data
        self.tables = self.data.get("tables", [])

    def extract(self, table_index: int = 0) -> Optional[Dict[str, Any]]:
        """
        Extrait le tableau à l'index donné et retourne un dictionnaire
        avec les en-têtes normalisés et les lignes de données.
        """
        if not self.tables or table_index >= len(self.tables):
            return None

        table = self.tables[table_index]
        grid = table.get("data", {}).get("grid", [])
        if not grid or len(grid) < 2:
            return None

        # La première ligne est supposée contenir les en-têtes de colonnes
        header_row = grid[0]
        raw_headers = [cell.get("text", "") for cell in header_row]
        # Normaliser chaque en-tête pour obtenir une clé JSON
        headers = [normalize_header(h) for h in raw_headers]

        # Les lignes suivantes sont les données
        data_rows = []
        for row in grid[1:]:
            row_data = [cell.get("text", "") for cell in row]
            data_rows.append(row_data)

        return {
            "headers": headers,
            "rows": data_rows
        }