def center_y(bbox):
    """Retourne l'ordonnée du centre de la bbox (origine haut-gauche)."""
    return (bbox["top"] + bbox["bottom"]) / 2

def center_x(bbox):
    return (bbox["left"] + bbox["right"]) / 2

def height(bbox):
    return bbox["bottom"] - bbox["top"]