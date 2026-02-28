import os
import json
import pandas as pd
from typing import Dict, Any, List, Optional
from docling.document_converter import DocumentConverter
from .config import OCR_LANG, USE_OCR, CELL_WIDTH, CELL_HEIGHT, MARGIN_TOP, MARGIN_LEFT

class DocumentIngestion:
    """
    Convertit tout document (PDF, image, Excel, CSV) en un JSON unifié
    contenant texte et coordonnées (origine haut-gauche).
    """

    def __init__(self, input_dir: str, output_dir: str):
        self.input_dir = input_dir
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

        self.doc_converter = DocumentConverter()

    def process_all(self) -> List[str]:
        """Traite tous les fichiers du dossier input et retourne les chemins JSON."""
        json_files = []
        for filename in os.listdir(self.input_dir):
            filepath = os.path.join(self.input_dir, filename)
            if os.path.isfile(filepath):
                print(f"Traitement de : {filename}")
                out_path = self.process_file(filepath)
                if out_path:
                    json_files.append(out_path)
        return json_files

    def process_file(self, filepath: str) -> Optional[str]:
        """Traite un fichier unique."""
        ext = os.path.splitext(filepath)[1].lower()
        base = os.path.splitext(os.path.basename(filepath))[0]

        if ext in ['.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.bmp']:
            data = self._process_pdf_image(filepath)
        elif ext in ['.xls', '.xlsx', '.csv']:
            data = self._process_spreadsheet(filepath)
        else:
            print(f"Format non supporté : {ext}")
            return None

        if data is None:
            return None

        out_path = os.path.join(self.output_dir, f"{base}.json")
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"JSON généré : {out_path}")
        return out_path

    def _process_pdf_image(self, filepath: str) -> Optional[Dict[str, Any]]:
        """Utilise Docling pour extraire texte et bounding boxes."""
        try:
            doc = self.doc_converter.convert(filepath)
            result = {
                "source": filepath,
                "pages": []
            }

            for page_num, page in enumerate(doc.pages, start=1):
                # Récupération robuste des éléments textuels
                text_items = self._get_text_items(page)
                if text_items is None:
                    print(f"Attributs de la page : {dir(page)}")
                    raise AttributeError("Impossible de trouver les éléments textuels dans la page")

                # Détermination des dimensions de la page
                page_width = self._get_page_width(page, text_items)
                page_height = self._get_page_height(page, text_items)

                page_elements = []
                for text_item in text_items:
                    # Vérifier que l'élément a les attributs nécessaires
                    if not hasattr(text_item, 'text') or not hasattr(text_item, 'bbox'):
                        continue
                    text = text_item.text
                    bbox = text_item.bbox
                    # Conversion en origine haut-gauche
                    left = bbox.l
                    right = bbox.r
                    top = page_height - bbox.t
                    bottom = page_height - bbox.b

                    element = {
                        "text": text,
                        "bbox": {
                            "left": left,
                            "top": top,
                            "right": right,
                            "bottom": bottom,
                            "page_height": page_height
                        },
                        "type": "text"
                    }
                    page_elements.append(element)

                # Tri approximatif (haut -> bas, gauche -> droite)
                page_elements.sort(key=lambda e: (e["bbox"]["top"], e["bbox"]["left"]))

                result["pages"].append({
                    "page_num": page_num,
                    "width": page_width,
                    "height": page_height,
                    "elements": page_elements
                })

            return result

        except Exception as e:
            print(f"Erreur Docling sur {filepath} : {e}")
            return None

    def _get_text_items(self, page):
        """Tente de récupérer les éléments textuels d'une page de différentes manières."""
        if hasattr(page, 'texts'):
            return page.texts
        elif hasattr(page, 'elements'):
            # Filtrer les éléments qui ont un attribut 'text'
            return [el for el in page.elements if hasattr(el, 'text')]
        elif hasattr(page, 'paragraphs'):
            return page.paragraphs
        elif hasattr(page, 'lines'):
            return page.lines
        elif hasattr(page, 'words'):
            return page.words
        else:
            # Essayer une méthode générique
            for attr in ['texts', 'elements', 'paragraphs', 'lines', 'words']:
                if hasattr(page, attr):
                    items = getattr(page, attr)
                    if items and len(items) > 0 and hasattr(items[0], 'text'):
                        return items
            return None

    def _get_page_width(self, page, text_items):
        """Détermine la largeur de la page de façon robuste."""
        if hasattr(page, 'width'):
            return page.width
        elif hasattr(page, 'size') and hasattr(page.size, 'width'):
            return page.size.width
        else:
            # Calcul à partir des bounding boxes
            return max((item.bbox.r for item in text_items if hasattr(item, 'bbox')), default=1000)

    def _get_page_height(self, page, text_items):
        """Détermine la hauteur de la page de façon robuste."""
        if hasattr(page, 'height'):
            return page.height
        elif hasattr(page, 'size') and hasattr(page.size, 'height'):
            return page.size.height
        else:
            # Calcul à partir des bounding boxes
            return max((item.bbox.t for item in text_items if hasattr(item, 'bbox')), default=1000)

    def _process_spreadsheet(self, filepath: str) -> Optional[Dict[str, Any]]:
        """Convertit Excel/CSV en éléments avec positions fictives."""
        try:
            if filepath.endswith('.csv'):
                df = pd.read_csv(filepath)
            else:
                df = pd.read_excel(filepath, sheet_name=0)

            elements = []
            for i, row in df.iterrows():
                for j, val in enumerate(row):
                    if pd.notna(val):
                        text = str(val)
                        left = MARGIN_LEFT + j * CELL_WIDTH
                        top = MARGIN_TOP + i * CELL_HEIGHT
                        right = left + CELL_WIDTH
                        bottom = top + CELL_HEIGHT
                        elements.append({
                            "text": text,
                            "bbox": {
                                "left": left,
                                "top": top,
                                "right": right,
                                "bottom": bottom,
                                "page_height": 2000  # arbitraire
                            },
                            "type": "cell",
                            "row": i,
                            "col": j
                        })

            total_height = MARGIN_TOP + len(df) * CELL_HEIGHT
            total_width = MARGIN_LEFT + len(df.columns) * CELL_WIDTH

            result = {
                "source": filepath,
                "pages": [{
                    "page_num": 1,
                    "width": total_width,
                    "height": total_height,
                    "elements": elements
                }]
            }
            return result

        except Exception as e:
            print(f"Erreur tableur {filepath} : {e}")
            return None