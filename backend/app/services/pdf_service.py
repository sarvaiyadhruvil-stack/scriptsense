import pdfplumber
import PyPDF2
from fastapi import HTTPException
from PIL import Image
import io
import os
from app.services.ocr_service import extract_text_from_image

# Optional dependency for converting PDF pages to images for scanned PDFs
try:
    from pdf2image import convert_from_path
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False

def extract_text_from_pdf(file_path: str) -> str:
    """
    Extracts text from PDF files using pdfplumber as primary,
    PyPDF2 as fallback, and page-by-page OCR as final fallback.
    """
    text = ""
    
    # 1. Try pdfplumber (best for layout and table preservation)
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
    except Exception as e:
        print(f"pdfplumber extraction failed: {e}")
        
    # 2. Try PyPDF2 as fallback
    if not text.strip():
        try:
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    extracted = page.extract_text()
                    if extracted:
                        text += extracted + "\n"
        except Exception as e:
            print(f"PyPDF2 fallback extraction failed: {e}")
            
    # 3. OCR Fallback for scanned PDFs
    if not text.strip() or len(text.strip()) < 50:
        if PDF2IMAGE_AVAILABLE:
            try:
                print(f"Attempting OCR on PDF pages: {file_path}")
                # Convert first 10 pages for processing
                images = convert_from_path(file_path, last_page=10)
                ocr_text_list = []
                
                # Save temp pages and run OCR on them
                temp_paths = []
                for i, img in enumerate(images):
                    temp_path = f"{file_path}_page_{i}.png"
                    img.save(temp_path, "PNG")
                    temp_paths.append(temp_path)
                    
                    try:
                        page_text = extract_text_from_image(temp_path)
                        if page_text:
                            ocr_text_list.append(page_text)
                    finally:
                        if os.path.exists(temp_path):
                            os.remove(temp_path)
                            
                if ocr_text_list:
                    text = "\n\n".join(ocr_text_list)
                    print("OCR successfully extracted text from PDF pages.")
            except Exception as e:
                print(f"PDF OCR failed: {e}. Ensure poppler is installed on the system.")
        else:
            print("OCR fallback skipped: pdf2image is not installed or poppler is missing.")
            
    if not text.strip():
        raise HTTPException(
            status_code=400,
            detail="Could not extract text from PDF. The document might be scanned and OCR engines could not read it. Please check file readability."
        )
        
    return text.strip()
