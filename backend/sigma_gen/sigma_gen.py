import os
import logging
import yaml
import openai
# Import utility functions
from utils.file_handler import read_csv_to_dict_list
from utils.filename_utils import is_valid_snake_case, has_yml_extension
from utils.text_sanitizer import remove_comments

from utils.sigma_utils import parse_output_to_sigma, test_sigma_cli, post_process_sigma

logger = logging.getLogger(__name__)

with open('prompts/system_prompt.txt', 'r', encoding='utf-8') as file:
    system_prompt = file.read()

client = openai.AsyncOpenAI(
    api_key=os.environ.get("OPENAI_API_KEY"),
    base_url=os.environ.get("OPENAI_BASE_URL"),
    )


async def generate_sigma(row):
    """
    Generates a valid sigma rule based of a TTP or just a detection approach
    """
    user_query = row["text_content"]
    logger.info(f"User query before removing comments: {user_query}")
    user_query = remove_comments(user_query)
    logger.info(f"User query sent: {user_query}")

    MAX_TRIES = 5
    attempt = 0
    sigma_candidate, filename = None, None
    while attempt < MAX_TRIES:
        attempt += 1
        response = await client.chat.completions.create(
            model="vertex_ai/claude4-sonnet",
            messages = [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_query
                    }
            ]
        )
        output = response.choices[0].message.content
        sigma_candidate, filename = parse_output_to_sigma(output)

        # Step 1: Check if sigma_candidate or filename is None
        if sigma_candidate is None:
            logger.info(f"⚠️  Attempt {attempt} — Sigma candidate is None (unparsable)")
            user_query += f"\n⚠️ The sigma rule was unparsable. Please ensure the sigma rule is properly formatted and contained between ```yaml and ``` markers."
            continue
        
        if filename is None:
            logger.info(f"⚠️  Attempt {attempt} — Filename is None")
            user_query += f"\n⚠️ No filename was provided. Please output a filename just after the sigma rule."
            continue

        # Step 2-3: Validate field names and quoting # TO REDO
        # Step 4: Validate sigma filename
        if not has_yml_extension(filename):
            logger.info(f"⚠️  Filename '{filename}' does not have .yml extension")
            user_query += f"\n⚠️ Filename '{filename}' must end with .yml extension and be in snake_case format."
            continue
        elif not is_valid_snake_case(filename[:-4]):
            logger.info(f"⚠️  Filename '{filename}' is not in snake_case format")
            user_query += f"\n⚠️ Filename '{filename}' is not in snake_case format. \
            Please provide a valid snake_case filename ending with .yml."
            continue
        
        # Step 5: Validate with Sigma CLI
        try:
            cli_feedback = await test_sigma_cli(sigma_candidate)
            logger.info(f"✅ CLI feedback: {cli_feedback}")
            break
        except Exception as e:
            logger.info(f"❌ Attempt {attempt} — Sigma CLI error: {e}")
            user_query += f"\n⚠️ Sigma CLI error:\n{e}"

    sigma_rule = post_process_sigma(sigma_candidate)

    return sigma_rule, filename

async def sigma_gen(csv_file_path, output_dir='logs/generated_sigmas/'):
    '''
    Generates Sigma rules from a CSV file containing TTP entries
    '''
    # Use custom output directory if provided, otherwise use default
    generated_sigma_dir = output_dir
    # Don't clear directories - we want incremental generation
    os.makedirs(generated_sigma_dir, exist_ok=True)

    # Read CSV file
    rows = read_csv_to_dict_list(csv_file_path)
    if not rows:
        logger.error("No rows found in CSV file")
        return

    total_rows = len(rows)
    successful_sigmas = 0
    failed_sigmas = 0
    
    logger.info(f"Starting sigma generation for {total_rows} rows")
    
    # --- Generate sigma rules and save them ---
    for i, row in enumerate(rows):
        try:
            # Generate the sigma rule and get the filename from agent
            sigma_rule, filename = await generate_sigma(row)

            file_path = os.path.join(generated_sigma_dir, filename)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(sigma_rule)

            successful_sigmas += 1
            logger.info(f"✅ Successfully generated sigma {i+1}/{total_rows}: {filename}")
            
        except Exception as e:
            failed_sigmas += 1
            logger.error(f"❌ Failed to generate sigma {i+1}/{total_rows} for {row.get('focus_on', 'unknown')}: {e}")
            continue

        # Log progress every 20 rules
        if (i + 1) % 20 == 0:
            logger.info(f"Progress: {i+1}/{total_rows} processed, {successful_sigmas} successful, {failed_sigmas} failed")
    
    # Final summary
    success_rate = (successful_sigmas / (successful_sigmas + failed_sigmas) * 100) if (successful_sigmas + failed_sigmas) > 0 else 0
    logger.info(f"@@@@@@@@@@@@@@ SIGMA GEN RESULTS @@@@@@@@@@@@@@")
    logger.info(f"Total rows processed: {total_rows}")
    logger.info(f"Generated sigmas: {successful_sigmas}")
    logger.info(f"Failed sigmas: {failed_sigmas}")
    logger.info(f"Success rate: {success_rate:.2f}%")
    
    # Return the output directory path for the API to use
    return generated_sigma_dir


