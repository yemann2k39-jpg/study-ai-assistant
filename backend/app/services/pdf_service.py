import pypdf
import logging

logger = logging.getLogger(__name__)

async def extract_text_from_pdf(file_path: str) -> str:
    """
    Reads a PDF file and extracts all text content.
    Uses pypdf which is lightweight and fast.
    """
    text = ""
    try:
        with open(file_path, "rb") as f:
            reader = pypdf.PdfReader(f)
            # Loop through all pages and extract text
            for page_num, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
                    
        logger.info(f"Extracted {len(text)} characters from {file_path}")
    except Exception as e:
        logger.error(f"Error extracting text from PDF: {e}")
        raise e
        
    return text