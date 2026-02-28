import re
import unicodedata

def normalize_header(header: str) -> str:
    """
    Convertit un en-tête de colonne en un nom de clé JSON valide :
    - minuscules
    - remplace les espaces et tirets par des underscores
    - supprime les caractères non alphanumériques (sauf underscore)
    - gère les accents (les remplace par leur équivalent ASCII)
    """
    if not header:
        return ""
    # Normaliser les accents (ex: é -> e)
    header = unicodedata.normalize('NFKD', header).encode('ASCII', 'ignore').decode('utf-8')
    # Mettre en minuscules
    header = header.lower()
    # Remplacer les caractères non alphanumériques par des underscores
    header = re.sub(r'[^a-z0-9]+', '_', header)
    # Supprimer les underscores en début/fin
    header = header.strip('_')
    return header