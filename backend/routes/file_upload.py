from fastapi import APIRouter, UploadFile, File
from fastapi.responses import FileResponse
from utils.file_handler import save_upload_to_temp, clear_temp_dir
from utils.big_df_from_folder import big_df_from_folder
from sigma_gen.sigma_gen import generate_sigma
from config import MAX_CONCURRENT_THREADS
import os
import tempfile
import zipfile
import logging
import asyncio

logger = logging.getLogger(__name__)
upload_router = APIRouter()

@upload_router.post("/")
async def upload_file(file: UploadFile = File(...)):
    """Upload file and generate Sigma rules, returning the ZIP file directly"""
    logger.info(f"📁 Starting file upload process for: {file.filename}")
    
    try:
        # Process the uploaded file and convert to CSV
        pptx_files = await save_upload_to_temp(file)
        csv_path = big_df_from_folder(pptx_files)
        
        # Read CSV to get the rows for processing
        from utils.file_handler import read_csv_to_dict_list
        rows = read_csv_to_dict_list(csv_path)
        if not rows:
            return {"status": "error", "message": "No data found in the uploaded files"}
        
        logger.info(f"🚀 Processing {len(rows)} rows with max {MAX_CONCURRENT_THREADS} concurrent threads")
        
        # Create output directory
        temp_output_dir = tempfile.mkdtemp(prefix="sigma_gen_")
        
        # Process all rows with controlled threading
        successful_files = await process_rows_batch(rows, temp_output_dir)
        
        # Create ZIP file with results
        if successful_files:
            zip_path = await create_results_zip(temp_output_dir, file.filename, successful_files)
            logger.info(f"📦 Created ZIP with {len(successful_files)} successful files")
            
            # Schedule cleanup after response
            asyncio.create_task(cleanup_after_delay(temp_output_dir, csv_path, zip_path, 300))
            
            # Return the ZIP file
            return FileResponse(
                path=zip_path,
                media_type='application/zip',
                filename=f"sigma_rules_{file.filename.replace('.zip', '').replace('.pptx', '')}.zip",
                headers={"Content-Disposition": f"attachment; filename=sigma_rules_{file.filename.replace('.zip', '').replace('.pptx', '')}.zip"}
            )
        else:
            # Cleanup empty directory
            await cleanup_after_delay(temp_output_dir, csv_path, None, 0)
            return {"status": "error", "message": "No sigma rules could be generated"}
        
    except Exception as e:
        logger.error(f"❌ Error processing file: {str(e)}")
        return {"status": "error", "message": str(e)}

async def process_rows_batch(rows: list, output_dir: str) -> list:
    """Process rows with controlled threading and return successful filenames"""
    
    logger.info(f"🔧 Processing {len(rows)} rows with max {MAX_CONCURRENT_THREADS} concurrent threads")
    
    # Create semaphore to limit concurrent threads
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_THREADS)
    successful_files = []
    
    async def process_single_row(row, index):
        """Process a single row - waits for semaphore before proceeding"""
        async with semaphore:  # This ensures max threads limit
            try:
                logger.debug(f"🔄 Processing row {index+1}/{len(rows)}")
                
                # Generate sigma rule
                sigma_rule, filename = await generate_sigma(row)
                
                # Save to file
                file_path = os.path.join(output_dir, filename)
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(sigma_rule)
                
                successful_files.append(filename)
                logger.info(f"✅ Generated sigma {index+1}/{len(rows)}: {filename}")
                
            except Exception as e:
                logger.error(f"❌ Failed row {index+1}: {e}")
    
    try:
        # Create tasks for all rows - semaphore will control actual concurrency
        logger.info(f"📋 Creating {len(rows)} tasks (max {MAX_CONCURRENT_THREADS} will run concurrently)")
        tasks = [process_single_row(row, i) for i, row in enumerate(rows)]
        
        # Wait for all tasks to complete
        await asyncio.gather(*tasks)
        
        logger.info(f"🎉 Processing completed. {len(successful_files)} successful files generated")
        return successful_files
        
    except Exception as e:
        logger.error(f"❌ Error in batch processing: {e}")
        return successful_files  # Return what we managed to process

async def create_results_zip(output_dir: str, original_filename: str, successful_files: list) -> str:
    """Create ZIP file with generated sigma rules"""
    # Clean filename for ZIP
    clean_filename = original_filename.replace('.zip', '').replace('.pptx', '')
    zip_path = os.path.join(tempfile.gettempdir(), f"sigma_rules_{clean_filename}.zip")
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for filename in successful_files:
            file_path = os.path.join(output_dir, filename)
            if os.path.exists(file_path):
                zipf.write(file_path, filename)
    
    logger.info(f"📦 Created ZIP: {zip_path} with {len(successful_files)} files")
    return zip_path

async def cleanup_after_delay(output_dir: str, csv_path: str, zip_path: str = None, delay: int = 300):
    """Clean up files after delay"""
    if delay > 0:
        logger.info(f"⏰ Scheduling cleanup in {delay} seconds")
        await asyncio.sleep(delay)
    
    try:
        # Clean up temp files
        if os.path.exists(output_dir):
            clear_temp_dir(output_dir)
            os.rmdir(output_dir)
            
        if os.path.exists(csv_path):
            os.remove(csv_path)
        
        # Clean up ZIP if exists
        if zip_path and os.path.exists(zip_path):
            os.remove(zip_path)
            
        logger.info(f"🧹 Cleanup completed")
            
    except Exception as e:
        logger.error(f"❌ Error cleaning up files: {e}")


