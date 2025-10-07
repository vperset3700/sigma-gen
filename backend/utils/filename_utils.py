import re
import logging

logger = logging.getLogger(__name__)

def is_valid_snake_case(text: str) -> bool:
    """
    Check if text follows proper snake_case format:
    - Only lowercase letters, numbers, and underscores
    - No consecutive underscores
    - No leading or trailing underscores
    """
    if not text:
        return False
    
    # Check basic pattern
    if not re.match(r'^[a-z0-9_]+$', text):
        return False
    
    # Check for consecutive underscores
    if '__' in text:
        return False
    
    # Check for leading/trailing underscores
    if text.startswith('_') or text.endswith('_'):
        return False
    
    return True

def has_yml_extension(filename: str) -> bool:
    """
    Check if filename ends with .yml extension.
    """
    return filename.lower().endswith('.yml')
