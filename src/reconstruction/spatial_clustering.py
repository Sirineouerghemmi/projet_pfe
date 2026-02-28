import numpy as np
from sklearn.cluster import DBSCAN
from typing import List, Dict, Any, Optional
from src.utils.geometry import center_y, center_x

class DoclingTableReconstructor:
    """
    Reconstruit la structure d'un tableau à partir du JSON produit par Docling.
    Utilise DBSCAN pour regrouper les éléments textuels en lignes et colonnes.
    """

    def __init__(self, eps_vertical: float = 10.0, eps_horizontal: float = 20.0,
                 min_samples: int = 1):
        """
        Args:
            eps_vertical: distance max en pixels pour deux éléments dans une même ligne.
            eps_horizontal: distance max pour deux éléments dans une même colonne.
            min_samples: nombre min d'éléments pour former un cluster.
        """
        self.eps_vertical = eps_vertical
        self.eps_horizontal = eps_horizontal
        self.min_samples = min_samples

    def reconstruct_from_file(self, json_path: str) -> Dict[str, Any]:
        """Charge le JSON Docling et applique la reconstruction."""
        import json
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return self.reconstruct(data)

    def reconstruct(self, docling_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Point d'entrée : reçoit le dictionnaire du JSON Docling.
        Retourne le même dictionnaire enrichi d'une clé "reconstructed_table".
        """
        # Récupération des informations de page
        pages_info = docling_data.get("pages", {})
        if not pages_info:
            raise ValueError("Aucune page trouvée dans le JSON Docling")

        # On traite la première page (adapter pour plusieurs pages si nécessaire)
        page_num = "1"  # ou la première clé
        if page_num not in pages_info:
            page_num = list(pages_info.keys())[0]

        page = pages_info[page_num]
        page_width = page.get("size", {}).get("width", 1000)
        page_height = page.get("size", {}).get("height", 1000)

        # Récupération de tous les éléments textuels de la page
        text_items = self._collect_text_items(docling_data, page_num)

        if not text_items:
            print("Aucun élément textuel trouvé pour la page", page_num)
            return docling_data

        # Étape 1 : regroupement en lignes
        lines = self._cluster_lines(text_items)

        # Étape 2 : pour chaque ligne, regroupement en colonnes
        cells = []
        for line_idx, line_elems in enumerate(lines):
            cols = self._cluster_columns(line_elems)
            for col_idx, col_elems in enumerate(cols):
                # Fusionner les textes de la cellule (s'il y en a plusieurs)
                cell_text = " ".join([e["text"] for e in col_elems]).strip()
                # Bbox englobante de la cellule
                bbox = self._merge_bbox([e["bbox"] for e in col_elems])
                cells.append({
                    "row": line_idx,
                    "col": col_idx,
                    "text": cell_text,
                    "bbox": bbox,
                    "elements": col_elems
                })

        # Construction de la grille
        num_rows = len(lines)
        num_cols = max([c["col"] for c in cells]) + 1 if cells else 0
        grid = [[{"text": ""} for _ in range(num_cols)] for _ in range(num_rows)]
        for cell in cells:
            grid[cell["row"]][cell["col"]] = {
                "text": cell["text"],
                "bbox": cell["bbox"]
            }

        # Ajout des métadonnées
        docling_data["reconstructed_table"] = {
            "num_rows": num_rows,
            "num_cols": num_cols,
            "cells": cells,
            "grid": grid
        }

        return docling_data

    def _collect_text_items(self, data: Dict, page_num: str) -> List[Dict]:
        """
        Récupère tous les éléments textuels de la page (depuis 'texts' et 'tables').
        Chaque élément retourné a la forme : {"text": str, "bbox": {"left", "top", "right", "bottom"}}
        """
        items = []

        # 1. Textes simples
        for text_item in data.get("texts", []):
            prov = text_item.get("prov", [])
            if not prov:
                continue
            # On prend la première provenance (souvent une seule)
            first_prov = prov[0]
            if str(first_prov.get("page_no")) != page_num:
                continue
            bbox = first_prov.get("bbox", {})
            # Docling donne des coordonnées avec origine BOTTOMLEFT (l, t, r, b)
            # Convertir en origine TOPLEFT
            left = bbox.get("l")
            bottom = bbox.get("b")
            right = bbox.get("r")
            top = bbox.get("t")
            # page_height nécessaire pour inversion
            # On récupère la hauteur depuis pages info
            page_height = self._get_page_height(data, page_num)
            # Conversion
            top_left_y = page_height - top
            bottom_left_y = page_height - bottom
            items.append({
                "text": text_item.get("text", ""),
                "bbox": {
                    "left": left,
                    "top": top_left_y,
                    "right": right,
                    "bottom": bottom_left_y
                }
            })

        # 2. Cellules de tableaux (si Docling a déjà détecté un tableau)
        for table in data.get("tables", []):
            prov = table.get("prov", [])
            if not prov or str(prov[0].get("page_no")) != page_num:
                continue
            # Le tableau peut contenir une grille dans table["data"]["grid"]
            grid = table.get("data", {}).get("grid", [])
            if not grid:
                continue
            page_height = self._get_page_height(data, page_num)
            for row in grid:
                for cell in row:
                    if not cell.get("text"):
                        continue
                    bbox = cell.get("bbox", {})
                    if not bbox:
                        continue
                    # bbox déjà en TOPLEFT (voir l'exemple)
                    left = bbox.get("l")
                    top = bbox.get("t")
                    right = bbox.get("r")
                    bottom = bbox.get("b")
                    # Vérifier l'origine (si coord_origin = TOPLEFT, pas de conversion)
                    # Dans l'exemple, c'est TOPLEFT, donc on garde tel quel
                    items.append({
                        "text": cell["text"],
                        "bbox": {
                            "left": left,
                            "top": top,
                            "right": right,
                            "bottom": bottom
                        }
                    })
        return items

    def _get_page_height(self, data: Dict, page_num: str) -> float:
        """Récupère la hauteur de la page depuis les métadonnées."""
        pages = data.get("pages", {})
        if page_num in pages:
            return pages[page_num].get("size", {}).get("height", 1000)
        return 1000

    def _cluster_lines(self, elements: List[Dict]) -> List[List[Dict]]:
        """Regroupe les éléments par ligne selon leur ordonnée centrale."""
        if not elements:
            return []
        # Préparer les coordonnées y du centre
        y_centers = np.array([[center_y(e["bbox"])] for e in elements])
        clustering = DBSCAN(eps=self.eps_vertical, min_samples=self.min_samples).fit(y_centers)
        labels = clustering.labels_

        # Organiser par cluster
        lines_dict = {}
        for el, label in zip(elements, labels):
            if label == -1:
                # Élément isolé : on lui donne un nouveau label unique
                # On va plutôt le traiter comme une ligne à part
                # Pour simplifier, on l'ajoute à une ligne dédiée
                continue
            lines_dict.setdefault(label, []).append(el)

        # Gérer les isolés (label -1) : les transformer en lignes individuelles
        isolated = [elements[i] for i, l in enumerate(labels) if l == -1]
        lines = list(lines_dict.values())
        for iso in isolated:
            lines.append([iso])

        # Trier les lignes par y moyen (du haut vers le bas)
        for line in lines:
            line.sort(key=lambda e: center_x(e["bbox"]))
        lines.sort(key=lambda line: np.mean([center_y(e["bbox"]) for e in line]))
        return lines

    def _cluster_columns(self, line_elements: List[Dict]) -> List[List[Dict]]:
        """Au sein d'une ligne, regroupe les éléments par colonne selon l'abscisse."""
        if not line_elements:
            return []
        x_centers = np.array([[center_x(e["bbox"])] for e in line_elements])
        clustering = DBSCAN(eps=self.eps_horizontal, min_samples=1).fit(x_centers)
        labels = clustering.labels_

        cols_dict = {}
        for el, label in zip(line_elements, labels):
            cols_dict.setdefault(label, []).append(el)

        cols = list(cols_dict.values())
        # Trier les colonnes par x moyen
        cols.sort(key=lambda col: np.mean([center_x(e["bbox"]) for e in col]))
        return cols

    def _merge_bbox(self, bboxes: List[Dict]) -> Dict[str, float]:
        """Calcule la bbox englobante d'une liste de bboxes."""
        left = min(b["left"] for b in bboxes)
        top = min(b["top"] for b in bboxes)
        right = max(b["right"] for b in bboxes)
        bottom = max(b["bottom"] for b in bboxes)
        return {"left": left, "top": top, "right": right, "bottom": bottom}