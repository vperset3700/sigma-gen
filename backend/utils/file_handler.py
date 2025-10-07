import os
import shutil
import zipfile
from fastapi import UploadFile
from typing import List
import logging
import csv
logger = logging.getLogger(__name__)

TEMP_DIR = "./temp_uploads"

def find_pptx_files(root_dir: str) -> List[str]:
    pptx_paths = set()  # Utilisation d'un set pour éviter les doublons
    for dirpath, _, filenames in os.walk(root_dir):
        for filename in filenames:
            if filename.lower().endswith(".pptx"):
                full_path = os.path.join(dirpath, filename)
                pptx_paths.add(os.path.abspath(full_path))
    return list(pptx_paths)

async def save_upload_to_temp(file: UploadFile) -> List[str]:
    clear_temp_dir(TEMP_DIR)
    os.makedirs(TEMP_DIR, exist_ok=True)

    # Nom unique pour éviter les collisions (ajout timestamp si besoin)
    filepath = os.path.join(TEMP_DIR, file.filename)

    # Sauvegarde temporaire du fichier reçu
    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    extracted_dir = None

    # .pptx direct : pas d'extraction nécessaire
    if filepath.lower().endswith(".pptx"):
        return [os.path.abspath(filepath)]

    # .zip : extraction
    elif filepath.lower().endswith(".zip"):
        extracted_dir = os.path.join(TEMP_DIR, f"{file.filename}_extracted")
        os.makedirs(extracted_dir, exist_ok=True)

        with zipfile.ZipFile(filepath, 'r') as zip_ref:
            zip_ref.extractall(extracted_dir)

        os.remove(filepath)  # Nettoyage du zip original

        return find_pptx_files(extracted_dir)

    # Type de fichier non supporté
    else:
        os.remove(filepath)
        raise ValueError("Fichier non supporté. Veuillez envoyer un .pptx ou une archive .zip contenant des .pptx.")

def clear_temp_dir(temp_dir):
    if os.path.exists(temp_dir):
        for filename in os.listdir(temp_dir):
            file_path = os.path.join(temp_dir, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.remove(file_path)
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
            except Exception as e:
                print(f"❌ Erreur en supprimant {file_path} : {e}")
    else:
        print(f"⚠️ Le dossier {temp_dir} n'existe pas.")

def read_csv_to_dict_list(csv_file_path):
    """
    Reads a CSV file and converts it to a list of dictionaries.
    """
    rows = []
    try:
        with open(csv_file_path, 'r', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                rows.append(dict(row))
        logger.info(f"Successfully read {len(rows)} rows from {csv_file_path}")
        return rows
    except Exception as e:
        logger.error(f"Failed to read CSV file {csv_file_path}: {e}")
        return []