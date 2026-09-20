import os
import aiofiles
from fastapi import UploadFile, HTTPException
from app.core.config import settings

ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg"}

MAGIC_BYTES = {
    "pdf": b"%PDF",
    "png": b"\x89PNG\r\n\x1a\n",
    "jpg": b"\xff\xd8\xff",
    "jpeg": b"\xff\xd8\xff",
}

async def validate_file(file: UploadFile) -> str:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Invalid file: No filename provided.", headers={"X-Error-Code": "FILE_EMPTY"})
    ext = file.filename.split(".")[-1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Only PDF and Images (PNG, JPG, JPEG) are allowed.",
            headers={"X-Error-Code": "FILE_TYPE_NOT_ALLOWED"}
        )
        
    # Read first few bytes for magic byte validation
    header = await file.read(8)
    await file.seek(0)
    
    expected_magic = MAGIC_BYTES.get(ext)
    if expected_magic and not header.startswith(expected_magic[:len(header)]):
        raise HTTPException(
            status_code=400,
            detail="File content does not match its extension.",
            headers={"X-Error-Code": "FILE_CORRUPTED"}
        )
        
    return ext

async def save_upload_file(upload_file: UploadFile, destination: str) -> str:
    try:
        async with aiofiles.open(destination, "wb") as out_file:
            while content := await upload_file.read(1024 * 1024):  # Read in chunks of 1MB
                await out_file.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not save file: {e}")
    finally:
        await upload_file.seek(0)  # Reset file cursor just in case
    return destination

def delete_file(file_path: str):
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        print(f"Error deleting file {file_path}: {e}")
