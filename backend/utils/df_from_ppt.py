import re
import os
from pathlib import Path
from typing import List, Dict, Tuple
from pptx import Presentation
from pptx.table import Table
import logging

logger = logging.getLogger(__name__)

def clean_cell_text(text: str) -> str:
    """Clean and normalize cell text content."""
    if not text:
        return ""
    
    # Remove extra whitespace and normalize line breaks
    text = re.sub(r'\s+', ' ', text.strip())
    
    # Handle special characters that might cause issues
    text = text.replace('\x0b', '\n')  # Vertical tab to newline
    text = text.replace('\r\n', '\n')
    text = text.replace('\r', '\n')
    
    return text

def extract_table_data_from_presentation(pptx_path: str) -> Tuple[List[Dict], str]:
    """Extract all tables from PowerPoint presentation and return as list of dicts."""
    presentation = Presentation(pptx_path)
    extracted_data = []
    focus_name = ""
    
    # Try to extract focus name from slide titles or text
    for slide in presentation.slides:
        for shape in slide.shapes:
            if hasattr(shape, 'text') and 'focus on' in shape.text.lower():
                # Extract focus name from text
                match = re.search(r'focus on:?\s*(.+?)(?:\n|$)', shape.text, re.IGNORECASE)
                if match:
                    focus_name = match.group(1).strip()
                    break
        if focus_name:
            break
    
    filename = os.path.basename(pptx_path)
    if not focus_name:
        focus_name = filename.replace('.pptx', '')
    
    for slide_idx, slide in enumerate(presentation.slides, 1):
        for shape in slide.shapes:
            if shape.has_table:
                table_rows = extract_table_data(shape.table, pptx_path, slide_idx, filename)
                extracted_data.extend(table_rows)
    
    return extracted_data, focus_name

def extract_table_data(table: Table, source_file: str, slide_number: int, filename: str) -> List[Dict]:
    """Extract data from a single table."""
    if len(table.rows) < 2:  # Need at least header + 1 data row
        return []
    
    # Get headers from first row
    headers = []
    for cell in table.rows[0].cells:
        headers.append(clean_cell_text(cell.text).lower())
    
    # Validate that we have the expected 4 columns
    expected_columns = ["behavior", "tactic", "technique", "detection approach"]
    
    if len(headers) != 4:
        logger.warning(f"Table in slide {slide_number} has {len(headers)} columns, expected 4")
        return []
    
    # Map column indices - be flexible with header matching
    column_mapping = {}
    for i, header in enumerate(headers):
        for expected in expected_columns:
            if expected.replace(' ', '').lower() in header.replace(' ', '').lower() or header.replace(' ', '').lower() in expected.replace(' ', '').lower():
                column_mapping[expected] = i
                break
    
    if len(column_mapping) != 4:
        logger.warning(f"Could not map all columns in slide {slide_number}: {headers}")
        return []
    
    # Extract data rows with inheritance logic
    extracted_rows = []
    last_behavior = ""
    last_tactic = ""
    last_technique = ""
    row_counter = 0
    
    for row_idx in range(1, len(table.rows)):
        row = table.rows[row_idx]
        
        behavior_raw = clean_cell_text(row.cells[column_mapping["behavior"]].text)
        tactic_raw = clean_cell_text(row.cells[column_mapping["tactic"]].text)
        technique_raw = clean_cell_text(row.cells[column_mapping["technique"]].text)
        detection_approach = clean_cell_text(row.cells[column_mapping["detection approach"]].text)
        
        # Clean comments from all columns
        behavior, behavior_comments = extract_comments_from_approach(behavior_raw)
        tactic, tactic_comments = extract_comments_from_approach(tactic_raw)
        technique, technique_comments = extract_comments_from_approach(technique_raw)
        
        # Skip rows that are completely empty
        if not any([behavior, tactic, technique, detection_approach]):
            continue
        
        # If detection_approach is empty, skip this row entirely
        if not detection_approach.strip():
            continue
        
        # Inherit from previous row if current fields are empty
        if not behavior.strip() and last_behavior:
            behavior = last_behavior
        if not tactic.strip() and last_tactic:
            tactic = last_tactic
        if not technique.strip() and last_technique:
            technique = last_technique
        
        # Update last values for inheritance (only if current values are not empty)
        if behavior.strip():
            last_behavior = behavior
        if tactic.strip():
            last_tactic = tactic
        if technique.strip():
            last_technique = technique
        
        # Handle multiple detection approaches
        detection_approaches = split_detection_approaches(detection_approach)
        
        for approach in detection_approaches:
            # Extract comments from approach and get cleaned version
            cleaned_approach, detection_comments = extract_comments_from_approach(approach.strip())
            
            # Collect all comments from all columns
            all_comments = []
            if behavior_comments:
                all_comments.append(f"Behavior: {behavior_comments}")
            if tactic_comments:
                all_comments.append(f"Tactic: {tactic_comments}")
            if technique_comments:
                all_comments.append(f"Technique: {technique_comments}")
            if detection_comments:
                all_comments.append(f"Detection: {detection_comments}")
            
            combined_comments = " | ".join(all_comments) if all_comments else None
            
            # Parse detection approach to extract structured fields
            log_source = extract_log_source(cleaned_approach)
            product = extract_product(cleaned_approach)
            category = extract_category(cleaned_approach)
            
            # Extract detection and hunting parts using the new logic
            detection_part, hunting_part = extract_detection_and_hunting(cleaned_approach)
            
            extracted_rows.append({
                'behavior': behavior,
                'tactic': tactic,
                'technique': technique,
                'detection approach': cleaned_approach,
                'comments': combined_comments,
                'log_source': log_source,
                'product': product,
                'category': category,
                'hunting': hunting_part if hunting_part else None,
                'detection': detection_part if detection_part else None,
                'filename': f"{filename}_{row_counter}"
            })
            row_counter += 1
    
    return extracted_rows

def split_detection_approaches(detection_text: str) -> List[str]:
    """Split detection approaches that contain multiple entries."""
    if not detection_text:
        return [""]
    
    # Pattern to detect multiple detection approaches
    # Look for patterns like "EDR | product: windows" or "SIEM | category: proxy"
    detection_pattern = r'((?:EDR|SIEM|Network|Host|Cloud)\s*\|[^|]*?\|[^|]*?(?=(?:EDR|SIEM|Network|Host|Cloud)\s*\||$))'
    
    matches = re.findall(detection_pattern, detection_text, re.DOTALL | re.IGNORECASE)
    
    if matches:
        # Clean up each match
        approaches = []
        for match in matches:
            cleaned = clean_detection_approach(match)
            if cleaned:
                approaches.append(cleaned)
        return approaches if approaches else [detection_text]
    else:
        # Check for other splitting patterns
        # Split on double newlines or specific keywords
        if '\n\n' in detection_text:
            parts = detection_text.split('\n\n')
            return [part.strip() for part in parts if part.strip()]
        
        # Split on detection keywords at the beginning of lines
        detection_keywords = ['EDR |', 'SIEM |', 'Network |', 'Host |', 'Cloud |']
        for keyword in detection_keywords:
            if detection_text.count(keyword) > 1:
                parts = detection_text.split(keyword)
                result = []
                for i, part in enumerate(parts):
                    if i == 0 and part.strip():
                        result.append(part.strip())
                    elif i > 0:
                        result.append(keyword + part.strip())
                return [part for part in result if part.strip()]
        
        return [detection_text]

def clean_detection_approach(approach: str) -> str:
    """Clean individual detection approach text."""
    # Remove extra whitespace and normalize
    approach = re.sub(r'\s+', ' ', approach.strip())
    
    # Remove trailing punctuation that might have been captured
    approach = re.sub(r'[,;]\s*$', '', approach)
    
    return approach

def extract_detection_and_hunting(text: str) -> Tuple[str, str]:
    """Extract detection and hunting parts from text, looking for 'Detection:' and 'Hunting:' markers."""
    if not text:
        return "", ""
    
    detection_part = ""
    hunting_part = ""
    
    # Look for "Detection:" or "detection:" and extract what follows
    detection_match = re.search(r'detection:\s*(.+?)(?=hunting:|$)', text, re.IGNORECASE | re.DOTALL)
    if detection_match:
        detection_part = detection_match.group(1).strip()
    
    # Look for "Hunting:" or "hunting:" and extract what follows
    hunting_match = re.search(r'hunting:\s*(.+?)(?=detection:|$)', text, re.IGNORECASE | re.DOTALL)
    if hunting_match:
        hunting_part = hunting_match.group(1).strip()
    
    # If no explicit markers found, use the old logic as fallback
    if not detection_part and not hunting_part:
        if 'hunting' in text.lower():
            hunting_part = text
        else:
            detection_part = text
    
    return detection_part, hunting_part

def extract_log_source(text: str) -> str:
    """Extract log source (EDR|SIEM) from detection approach."""
    if not text:
        return ""
    
    match = re.search(r'\b(EDR|SIEM)\b', text, re.IGNORECASE)
    return match.group(1).upper() if match else ""

def extract_product(text: str) -> str:
    """Extract product from detection approach."""
    if not text:
        return ""
    
    match = re.search(r'product:\s*(\w+)', text, re.IGNORECASE)
    return match.group(1).lower().strip() if match else ""

def extract_category(text: str) -> str:
    """Extract category from detection approach."""
    if not text:
        return ""
    
    match = re.search(r'category:\s*([^|]+)', text, re.IGNORECASE)
    return match.group(1).lower().strip() if match else ""

def extract_comments_from_approach(approach: str) -> Tuple[str, str]:
    """Extract comments from detection approach and return cleaned approach and comments separately."""
    if not approach:
        return "", ""
    
    # Patterns to match different types of comments
    comment_patterns = [
        # /!\ warnings
        r'/!\\?\s*(.+?)(?=\n|$)',
        # Example: / Examples: ...
        r'Examples?:\s*(.+?)(?=\n\n|\n(?=[A-Z])|$)',
        # Note: / Notes: ...
        r'Notes?:\s*(.+?)(?=\n\n|\n(?=[A-Z])|$)'
    ]
    
    all_comments = []
    cleaned_approach = approach
    
    # Extract each type of comment
    for pattern in comment_patterns:
        matches = re.findall(pattern, approach, re.IGNORECASE | re.MULTILINE | re.DOTALL)
        for match in matches:
            # Clean up the matched comment
            comment = re.sub(r'\s+', ' ', match.strip())
            if comment:
                all_comments.append(comment)
    
    # Remove all comment patterns from the original approach
    comment_removal_patterns = [
        r'/!\\?[^\n]*',                     # /!\ warnings
        r'Examples?:\s*[^\n]*(?:\n[^\n]*)*', # Example/Examples blocks
        r'Notes?:\s*[^\n]*(?:\n[^\n]*)*'     # Note/Notes blocks
    ]
    
    for pattern in comment_removal_patterns:
        cleaned_approach = re.sub(pattern, '', cleaned_approach, flags=re.IGNORECASE | re.MULTILINE)
    
    # Clean up extra whitespace and newlines
    cleaned_approach = re.sub(r'\s+', ' ', cleaned_approach.strip())
    cleaned_approach = re.sub(r'\n+', '\n', cleaned_approach).strip()
    
    if all_comments:
        # Join multiple comments with " | "
        extracted_comments = " | ".join(all_comments)
        return cleaned_approach, extracted_comments
    else:
        return approach, ""

def create_text_content(row_dict: Dict) -> str:
    """Creates whole TTP description to feed to sigma generator."""
    text_content_parts = []
    
    # Add threat actor info (equivalent to "behavior" in TTP format)
    if row_dict.get('focus_on') and row_dict['focus_on']:
        text_content_parts.append(f"Threat actor: {row_dict['focus_on']}")
    
    # Add behavior (map to "Behavior" prefix like in TTP)
    if row_dict.get('behavior') and row_dict['behavior']:
        text_content_parts.append(f"Behavior: {row_dict['behavior']}")
    
    # Add MITRE technique (same format as TTP)
    if row_dict.get('technique') and row_dict['technique']:
        text_content_parts.append(f"MITRE Technique: {row_dict['technique']}")
    
    # Add log source category (same format as TTP)
    if row_dict.get('category') and row_dict['category']:
        text_content_parts.append(f"Log Source Category: {row_dict['category']}")
    
    # Add log source product (same format as TTP)
    if row_dict.get('product') and row_dict['product']:
        text_content_parts.append(f"Log Source Product: {row_dict['product']}")
    
    # Add detection approach (this will be used as the main detection field)
    if row_dict.get('detection') and row_dict['detection']:
        text_content_parts.append(f"Detection Approach: {row_dict['detection']}")

    # Add hunting approach (this will be used as the main detection field)
    if row_dict.get('hunting') and row_dict['hunting']:
        text_content_parts.append(f"Detection Approach: {row_dict['hunting']}")
    
    return "\n".join(text_content_parts)

def df_from_ppt(ppt_path: str) -> Tuple[List[Dict], List]:
    """
    Main function to extract data from PowerPoint file.
    Returns list of dictionaries (replacing pandas DataFrame) and bad_data list.
    """
    try:
        extracted_data, focus_name = extract_table_data_from_presentation(ppt_path)
        filename = os.path.basename(ppt_path)
        
        # Process each row to add focus_on and text_content
        processed_data = []
        for i, row in enumerate(extracted_data):
            # Add focus_on field
            row['focus_on'] = focus_name
            
            # Update filename to include index
            row['filename'] = f"{filename}_{i}"
            
            # Create text_content field
            row['text_content'] = create_text_content(row)
            
            # Reorder fields to match old format (focus_on first)
            ordered_row = {
                'focus_on': row['focus_on'],
                'behavior': row['behavior'],
                'tactic': row['tactic'],
                'technique': row['technique'],
                'detection approach': row['detection approach'],
                'comments': row.get('comments'),
                'log_source': row['log_source'],
                'product': row['product'],
                'category': row['category'],
                'hunting': row['hunting'],
                'detection': row['detection'],
                'filename': row['filename'],
                'text_content': row['text_content']
            }
            processed_data.append(ordered_row)
        
        logger.info(f"Successfully extracted {len(processed_data)} rows from {ppt_path}")
        return processed_data, []  # No bad_data with new parsing method
        
    except Exception as e:
        logger.error(f"Error processing PowerPoint file '{ppt_path}': {e}")
        return [], []