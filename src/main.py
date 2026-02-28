#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import argparse
import json
from business_objects.builder import BusinessObjectBuilder

def main():
    parser = argparse.ArgumentParser(description="Pipeline d'extraction et structuration de tableaux")
    parser.add_argument("--input", type=str, default="data/output",
                        help="Dossier contenant les JSON Docling")
    parser.add_argument("--file", type=str, help="Nom d'un fichier JSON spécifique")
    args = parser.parse_args()

    input_dir = args.input
    if not os.path.isdir(input_dir):
        print(f"Le dossier {input_dir} n'existe pas.")
        return

    if args.file:
        json_files = [os.path.join(input_dir, args.file)]
    else:
        json_files = [os.path.join(input_dir, f) for f in os.listdir(input_dir)
                      if f.endswith('.json')]

    for json_path in json_files:
        print(f"\nTraitement de : {json_path}")
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Construction des objets métier directement à partir du tableau Docling
            builder = BusinessObjectBuilder(data)
            business_objects = builder.build_with_context()

            business_path = json_path.replace('.json', '_business.json')
            with open(business_path, 'w', encoding='utf-8') as f:
                json.dump(business_objects, f, indent=2, ensure_ascii=False)
            print(f"Objets métier sauvegardés : {business_path}")

        except Exception as e:
            print(f"Erreur lors du traitement : {e}")

if __name__ == "__main__":
    main()