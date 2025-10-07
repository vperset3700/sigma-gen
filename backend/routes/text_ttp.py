from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional
import logging

# Import sigma generation functions
from sigma_gen.sigma_gen import generate_sigma

logger = logging.getLogger(__name__)
text_ttp_router = APIRouter()

class TTPRequest(BaseModel):
    behavior: Optional[str] = Field(default="", description="Optional behavior description")
    mitre_technique: Optional[str] = Field(default="", description="Optional MITRE technique (e.g., T1055)")
    category: Optional[str] = Field(default="", description="Optional log source category")
    product: Optional[str] = Field(default="", description="Optional log source product")
    detection_approach: str = Field(..., description="Mandatory detection approach description")

def preprocess_ttp_to_row(ttp_data: TTPRequest) -> dict:
    """
    Convert TTP request data to the row format expected by sigma_gen functions
    """
    # Concatenate all provided fields to create text_content
    text_content_parts = []
    if ttp_data.behavior:
        text_content_parts.append(f"Behavior: {ttp_data.behavior}")
    if ttp_data.mitre_technique:
        text_content_parts.append(f"MITRE Technique: {ttp_data.mitre_technique}")
    if ttp_data.category:
        text_content_parts.append(f"Log Source Category: {ttp_data.category}")
    if ttp_data.product:
        text_content_parts.append(f"Log Source Product: {ttp_data.product}")
    text_content_parts.append(f"Detection Approach: {ttp_data.detection_approach}")
    
    text_content = "\n".join(text_content_parts)
    
    # Create row dict in the format expected by sigma_gen functions
    row = {
        "text_content": text_content,
    }
    
    return row

@text_ttp_router.post("/generate-sigma")
async def generate_sigma_from_ttp(ttp_request: TTPRequest):
    """
    Generate a Sigma rule from TTP text description using existing sigma_gen functions
    """
    logger.info(f"🔄 Generating Sigma rule from TTP text data")
    
    try:
        # Validate required field
        if not ttp_request.detection_approach.strip():
            raise HTTPException(
                status_code=400,
                detail="Detection approach is required and cannot be empty"
            )
        
        # Preprocess TTP data to row format
        row = preprocess_ttp_to_row(ttp_request)
        
        # Generate the sigma rule using existing function
        sigma_rule, filename = await generate_sigma(row)
        
        logger.info(f"✅ Successfully generated sigma rule: {filename}")
        
        return JSONResponse(content={
            "status": "success",
            "message": "Sigma rule generated successfully",
            "filename": filename,
            "sigma_rule": sigma_rule
        })
        
    except HTTPException:
        raise  # Re-raise HTTP exceptions as-is
    except Exception as e:
        logger.error(f"❌ Error generating sigma rule: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate sigma rule: {str(e)}"
        )
