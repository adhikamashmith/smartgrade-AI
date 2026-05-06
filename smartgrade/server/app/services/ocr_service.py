from google import genai
from google.genai import types
from typing import List
import logging
from pathlib import Path

logger = logging.getLogger(__name__)
GEMINI_API_KEY = ""

# Mock mode flag - set to True to use mock OCR data instead of calling API
USE_MOCK_OCR = False  # Set to False to use real Google Gemini OCR


class OCRService:
    """Service for extracting text from images/PDFs using Google Gemini API"""
    
    def __init__(self):
        try:
            self.client = genai.Client(api_key=GEMINI_API_KEY)
            self.model_name = "gemini-2.5-flash-lite"
            logger.info("Google Gemini OCR client initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing Gemini API client: {e}")
            raise

    @staticmethod
    def _detect_mime_type(file_bytes: bytes) -> str:
        if file_bytes.startswith(b"%PDF"):
            return "application/pdf"
        if file_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        if file_bytes.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        return "application/octet-stream"
    
    async def extract_text_from_file(self, file_bytes: bytes) -> str:
        """
        Extract text from image or PDF file using Gemini Vision
        
        Args:
            file_bytes: Binary file data (image or PDF)
            
        Returns:
            str: Extracted text content
        """
        try:
            # Use mock OCR data if enabled
            if USE_MOCK_OCR:
                logger.info("Using mock OCR data (USE_MOCK_OCR=True)")
                mock_file_path = Path(__file__).parent.parent.parent / "mock_ocr_text.txt"
                
                if mock_file_path.exists():
                    with open(mock_file_path, 'r', encoding='utf-8') as f:
                        mock_text = f.read().strip()
                    logger.info(f"Successfully loaded mock OCR text ({len(mock_text)} characters)")
                    return mock_text
                else:
                    logger.warning(f"Mock OCR file not found at {mock_file_path}, using default mock data")
                    # Default mock data if file doesn't exist
                    return """Question 1: Define photosynthesis and explain its importance
Answer: Photosynthesis is the process where plants use sunlight, water, and carbon dioxide to produce glucose and oxygen. It is important because it produces oxygen for breathing and food for organisms.

Question 2: What are the main parts of a cell?
Answer: The main parts of a cell are: nucleus, cytoplasm, cell membrane, mitochondria, and chloroplasts (in plant cells).

Question 3: Explain cellular respiration
Answer: Cellular respiration is the process of breaking down glucose to release energy in the form of ATP. It occurs in mitochondria and requires oxygen.

Question 4: Describe the function of mitochondria
Answer: Mitochondria are known as the powerhouse of the cell. They generate ATP through cellular respiration and provide energy for cellular activities.

Question 5: What is the role of chloroplasts?
Answer: Chloroplasts contain chlorophyll and are responsible for photosynthesis in plant cells. They convert light energy into chemical energy."""
            
            # Real OCR using Google Gemini
            # Create prompt for OCR
            prompt = """Extract all text from this image. This is a student's answer sheet.
            
Please transcribe ALL the text exactly as it appears, maintaining:
- Question numbers
- Student's answers
- Any calculations or diagrams described in text
- Proper formatting and line breaks

Provide ONLY the extracted text, nothing else."""
            
            mime_type = self._detect_mime_type(file_bytes)
            file_part = types.Part.from_bytes(data=file_bytes, mime_type=mime_type)
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=[prompt, file_part],
            )
            
            text = response.text.strip()
            
            logger.info(f"Successfully extracted {len(text)} characters from document using Gemini")
            return text
            
        except Exception as e:
            logger.error(f"Error extracting text from file: {e}")
            raise
    
    async def extract_text_with_structure(self, file_bytes: bytes) -> List[dict]:
        """
        Extract text with structured question-answer format
        
        Args:
            file_bytes: Binary file data
            
        Returns:
            List[dict]: List of text blocks with metadata
        """
        try:
            prompt = """Extract text from this answer sheet and structure it by questions.
            
Return a structured format identifying each question and its answer.
For each question found, extract:
- Question number
- The student's answer text

Provide the extracted text maintaining the question structure."""
            
            mime_type = self._detect_mime_type(file_bytes)
            file_part = types.Part.from_bytes(data=file_bytes, mime_type=mime_type)
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=[prompt, file_part],
            )
            
            text = response.text.strip()
            
            # Simple structure: split by question patterns
            blocks = [{
                "text": text,
                "confidence": 0.95  # Gemini typically has high accuracy
            }]
            
            return blocks
            
        except Exception as e:
            logger.error(f"Error extracting structured text: {e}")
            raise


# Global OCR service instance
ocr_service = OCRService()
