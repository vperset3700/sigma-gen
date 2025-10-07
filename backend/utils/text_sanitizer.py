import re
import logging

logger = logging.getLogger(__name__)

def remove_comments(text: str) -> str:
    """
    Remove comment lines from detection text. Removes entire lines that start with 
    comment indicators like "note", "exemple", "ex", "/!", etc.
    
    Args:
        text: The text to clean
        
    Returns:
        Text with comment lines removed
    """
    if not text:
        return ""
    
    original_text = text
    
    # Define pattern to match lines starting with comment words
    # Matches lines that start with: note, example, ex:, /! (case insensitive)
    # and removes the entire line including the newline
    comment_line_pattern = r'(?i)^(note|example|ex:|/!).*\n?'
    
    # Remove all matching comment lines
    cleaned_text = re.sub(comment_line_pattern, '', text, flags=re.MULTILINE)
    
    # Clean up any extra whitespace
    cleaned_text = cleaned_text.strip()
    
    if cleaned_text != original_text:
        logger.info(f"Removed comment lines from detection text")
        logger.debug(f"Original: {original_text[:100]}...")
        logger.debug(f"Cleaned: {cleaned_text[:100]}...")
    
    return cleaned_text
