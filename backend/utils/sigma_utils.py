import re
import logging
import tempfile
import subprocess
import os
from datetime import date
import uuid

logger = logging.getLogger(__name__)

def parse_output_to_sigma(output):
    """
    Parse LLM output to extract sigma rule and filename.
    
    Expected format:
    '''
    ```yaml
    {sigma_rule}
    ```
    {sigma_filename.yml}
    '''
    
    Args:
        output (str): LLM output containing sigma rule and filename
        
    Returns:
        tuple: (sigma_rule_yaml_text, filename) or (None, None) if parsing fails
    """
    try:
        # Remove leading/trailing whitespace
        output = output.strip()
        
        # Extract YAML content between ```yaml and ```
        yaml_pattern = r'```yaml\s*(.*?)\s*```'
        yaml_match = re.search(yaml_pattern, output, re.DOTALL)
        
        if not yaml_match:
            logger.error("No YAML block found in LLM output")
            return None, None
        
        # Keep the YAML content as raw text (no parsing)
        yaml_content = yaml_match.group(1).strip()
        
        # Extract filename after the YAML block
        # Find the end of the YAML block and look for filename
        yaml_end = yaml_match.end()
        remaining_text = output[yaml_end:].strip()
        
        # Look for .yml filename in the remaining text
        filename_pattern = r'([a-zA-Z0-9_-]+\.yml)'
        filename_match = re.search(filename_pattern, remaining_text)
        
        if filename_match:
            filename = filename_match.group(1).strip()
        else:
            filename = None
        
        return yaml_content, filename
        
    except Exception as e:
        logger.error(f"Error parsing LLM output: {e}")
        return None, None
    
# Sigma CLI tool
async def test_sigma_cli(yaml_string: str) -> str:
    """
    Test a Sigma rule YAML string using the sigma CLI.
    Saves the YAML string directly to temp file without parsing.
    Returns success message on success, or raises exception on failure.
    """
    # Save YAML string directly to a temporary YAML file (no parsing)
    with tempfile.NamedTemporaryFile("w+", suffix=".yml", delete=False) as tf:
        tf.write(yaml_string)
        tf.flush()
        path = tf.name

    try:
        result = subprocess.run(
            ["sigma", "convert", path, "-t", "splunk", "--without-pipeline"],
            text=True, capture_output=True, check=True
        )
        return "✅ Sigma CLI success, the rule is valid"

    except subprocess.CalledProcessError as e:
        err = e.stderr.strip()
        raise Exception(f"Sigma CLI failed:\n{err}")

    finally:
        try:
            os.unlink(path)
        except OSError:
            pass

def post_process_sigma(yaml_string: str) -> str:
    """
    Post-process a Sigma rule YAML string to update date and id fields.
    Uses only string manipulations, no YAML parsing.
    
    Args:
        yaml_string (str): The raw YAML string
        
    Returns:
        str: The processed YAML string with updated date and id fields
    """
    if not yaml_string:
        return yaml_string
    
    # Get today's date in YYYY-MM-DD format
    today_date = date.today().strftime("%Y-%m-%d")
    
    # Generate a new UUID4
    new_uuid = str(uuid.uuid4())
    
    # Replace date field - replace everything after "date:" until newline
    date_pattern = r'^(\s*date:).*$'
    yaml_string = re.sub(date_pattern, f'\\1 {today_date}', yaml_string, flags=re.MULTILINE)
    
    # Replace id field - replace everything after "id:" until newline
    id_pattern = r'^(\s*id:).*$'
    yaml_string = re.sub(id_pattern, f'\\1 {new_uuid}', yaml_string, flags=re.MULTILINE)
    
    return yaml_string
