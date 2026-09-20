import os
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from fastapi import HTTPException

# Lazy loaded EasyOCR reader
_reader = None

def get_ocr_reader():
    global _reader
    if _reader is None:
        try:
            import easyocr
            # Load English reader. easyocr automatically uses GPU if CUDA is available, otherwise falls back to CPU
            _reader = easyocr.Reader(['en'], gpu=False)  # Force gpu=False to prevent driver issues on local development unless user configures it.
        except Exception as e:
            print(f"Error initializing EasyOCR: {e}")
            raise HTTPException(
                status_code=500,
                detail="OCR Engine initialization failed. Please contact administrator."
            )
    return _reader

def preprocess_image(image_path: str) -> Image.Image:
    """
    Applies preprocessing to the image (grayscale, binarization, resizing, contrast enhancement)
    to optimize OCR accuracy.
    """
    img = Image.open(image_path)
    
    # 1. Convert to grayscale
    img = img.convert('L')
    
    # 2. Resize to enhance detail if image is small
    w, h = img.size
    if w < 1000 or h < 1000:
        img = img.resize((w * 2, h * 2), Image.Resampling.LANCZOS)
        
    # 3. Enhance contrast
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(2.0)
    
    # 4. Apply a mild sharpening filter
    img = img.filter(ImageFilter.SHARPEN)
    
    return img

def extract_text_from_image(file_path: str) -> str:
    """
    Processes the image and extracts text using EasyOCR.
    """
    try:
        # Preprocess the image
        processed_img = preprocess_image(file_path)
        
        # EasyOCR requires a numpy array, file path, or bytes. Let's convert PIL image to numpy array
        img_np = np.array(processed_img)
        
        reader = get_ocr_reader()
        # Perform OCR
        results = reader.readtext(img_np, paragraph=True)
        
        # Combine text segments
        text_lines = [res[1] for res in results]
        text = "\n".join(text_lines)
        
        # Fallback to unprocessed image OCR if no text extracted
        if not text.strip():
            img_raw = np.array(Image.open(file_path).convert('RGB'))
            results = reader.readtext(img_raw, paragraph=True)
            text = "\n".join([res[1] for res in results])
            
        return text.strip()
    except Exception as e:
        print(f"EasyOCR image text extraction failed: {e}")
        # Try a quick fallback using pytesseract if available, else raise error
        try:
            import pytesseract
            img = Image.open(file_path)
            text = pytesseract.image_to_string(img)
            if text.strip():
                return text.strip()
        except Exception as py_err:
            print(f"Pytesseract fallback failed: {py_err}")
            
        raise HTTPException(
            status_code=400,
            detail=f"OCR failed to process image: {str(e)}"
        )
