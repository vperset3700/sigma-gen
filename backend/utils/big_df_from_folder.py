from utils.df_from_ppt import df_from_ppt
import os
import tempfile
import logging
import csv

logger = logging.getLogger(__name__)

def big_df_from_folder(files):
    """
    Process multiple PowerPoint files and concatenate results.
    Now returns a temporary CSV file path containing all processed data.
    """
    all_data = []
    logger.info(f"{len(files)} fichiers PPTX trouvés")

    for ppt_path in files:
        try:
            data_rows, bad_data = df_from_ppt(ppt_path)
            all_data.extend(data_rows)  # Extend instead of concat since we're using lists
            if bad_data:
                logger.warning(f"⚠️ {len(bad_data)} lignes problématiques dans {ppt_path}")
        except AttributeError as e:
            logger.error(f"⛔ Erreur dans {ppt_path} \n {e}")
        except Exception as e:
            logger.error(f"⛔ Erreur inattendue dans {ppt_path}: {e}")

    if not all_data:
        logger.warning("Aucune donnée extraite des fichiers PowerPoint")
        return None

    # Save to a temporary CSV file
    temp_dir = tempfile.gettempdir()
    temp_csv_path = os.path.join(temp_dir, "big_df_temp.csv")

    # Delete if exists
    if os.path.exists(temp_csv_path):
        os.remove(temp_csv_path)

    # Write all data to CSV
    if all_data:
        # Get all field names from the first row (they should all have the same structure)
        fieldnames = list(all_data[0].keys())
        
        with open(temp_csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_data)
        
        logger.info(f"DataFrame saved to temporary CSV: {temp_csv_path}")
        logger.info(f"Total rows processed: {len(all_data)}")
    else:
        logger.error("No data to save to CSV")
        return None

    return temp_csv_path

