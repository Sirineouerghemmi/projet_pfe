# src/business_objects/builder.py

from typing import Dict, List, Any
from src.table_extractor.docling_table import DoclingTableExtractor
from .cleaner import parse_amount

class BusinessObjectBuilder:
    """
    Construit des objets métier à partir de la table Docling.
    Les clés sont les en-têtes normalisés des colonnes.
    """

    def __init__(self, docling_json: Dict[str, Any]):
        self.data = docling_json
        self.extractor = DoclingTableExtractor(docling_json)
        self.table_data = self.extractor.extract()
        self.headers = self.table_data["headers"] if self.table_data else []
        self.rows = self.table_data["rows"] if self.table_data else []

    def build(self) -> List[Dict[str, Any]]:
        """
        Construit une liste d'objets métier. Chaque objet a pour clés
        les en-têtes normalisés et pour valeurs les données correspondantes.
        """
        if not self.headers or not self.rows:
            return []

        objects = []
        for row in self.rows:
            obj = {}
            for col_idx, header in enumerate(self.headers):
                if col_idx < len(row):
                    raw_value = row[col_idx]
                    # On peut tenter de parser les nombres si nécessaire
                    # mais on garde la chaîne d'origine pour flexibilité
                    # Option : essayer de convertir en nombre si possible
                    # Ici on laisse en chaîne pour l'instant
                    obj[header] = raw_value
            objects.append(obj)
        return objects

    def build_with_context(self) -> Dict[str, Any]:
        """
        Version enrichie avec contexte (métadonnées supplémentaires).
        """
        items = self.build()
        result = {"items": items}
        # Extraire des informations supplémentaires du document
        for text_item in self.data.get("texts", []):
            text = text_item.get("text", "")
            if "OMV" in text:
                result["supplier"] = text.strip()
            if "MONTH ENDED" in text.upper():
                result["month_ended"] = text.replace("MONTH ENDED:", "").strip()
        return result