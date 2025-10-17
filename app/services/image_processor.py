"""Image processing utilities for extracting text and metadata from images."""

import io
import os
import uuid
from typing import List, Dict, Any, Optional, Tuple
from PIL import Image, ExifTags
import cv2
import pytesseract
import numpy as np
from fastapi import UploadFile, HTTPException

from app.core.config import settings
from app.models.models import DocumentChunk


class ImageProcessor:
    """Handles processing of various image formats."""
    
    def __init__(self):
        self.max_image_size = settings.max_image_size
        self.image_storage_path = settings.image_storage_path
        self.enable_ocr = settings.enable_ocr
        
        # Create image storage directory if it doesn't exist
        os.makedirs(self.image_storage_path, exist_ok=True)
        
        # Configure Tesseract if available
        try:
            pytesseract.get_tesseract_version()
        except Exception:
            print("Warning: Tesseract OCR not available. OCR functionality will be disabled.")
            self.enable_ocr = False
    
    async def validate_image(self, file: UploadFile) -> None:
        """Validate uploaded image file."""
        # Check file size
        if file.size and file.size > self.max_image_size:
            raise HTTPException(
                status_code=413,
                detail=f"Image size ({file.size} bytes) exceeds maximum allowed size ({self.max_image_size} bytes)"
            )
        
        # Check file extension
        file_extension = self._get_file_extension(file.filename)
        image_extensions = ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'webp']
        if file_extension not in image_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Image type '{file_extension}' not allowed. Allowed types: {', '.join(image_extensions)}"
            )
    
    def _get_file_extension(self, filename: str) -> str:
        """Extract file extension from filename."""
        return filename.lower().split('.')[-1] if '.' in filename else ''
    
    async def process_image(self, file: UploadFile, index_name: str, user_id: str) -> List[DocumentChunk]:
        """Process uploaded image and extract text and metadata."""
        await self.validate_image(file)
        
        # Read image content
        content = await file.read()
        
        # Save image to storage
        image_url = await self._save_image(content, file.filename, index_name, user_id)
        
        # Extract metadata
        metadata = await self._extract_image_metadata(content)
        
        # Extract text using OCR if enabled
        extracted_text = ""
        if self.enable_ocr:
            extracted_text = await self._extract_text_from_image(content)
        
        # Create chunks
        chunks = []
        if extracted_text.strip():
            # Create text chunks from OCR results
            text_chunks = self._create_text_chunks(extracted_text, file.filename)
            for i, text_chunk in enumerate(text_chunks):
                chunk_metadata = metadata.copy()
                chunk_metadata.update({
                    "filename": file.filename,
                    "file_type": "image",
                    "ocr_text": True,
                    "image_url": image_url
                })
                
                chunks.append(DocumentChunk(
                    content=text_chunk,
                    metadata=chunk_metadata,
                    chunk_index=i,
                    image_url=image_url,
                    is_image=True
                ))
        else:
            # Create a single chunk with image description if no text found
            image_description = self._generate_image_description(metadata)
            chunk_metadata = metadata.copy()
            chunk_metadata.update({
                "filename": file.filename,
                "file_type": "image",
                "ocr_text": False,
                "image_url": image_url
            })
            
            chunks.append(DocumentChunk(
                content=image_description,
                metadata=chunk_metadata,
                chunk_index=0,
                image_url=image_url,
                is_image=True
            ))
        
        return chunks
    
    async def _save_image(self, content: bytes, filename: str, index_name: str, user_id: str) -> str:
        """Save image to storage and return URL."""
        # Generate unique filename
        file_extension = self._get_file_extension(filename)
        unique_filename = f"{uuid.uuid4()}.{file_extension}"
        
        # Create user-specific directory
        user_dir = os.path.join(self.image_storage_path, user_id, index_name)
        os.makedirs(user_dir, exist_ok=True)
        
        # Save image
        image_path = os.path.join(user_dir, unique_filename)
        with open(image_path, 'wb') as f:
            f.write(content)
        
        # Return relative URL path
        return f"/images/{user_id}/{index_name}/{unique_filename}"
    
    async def _extract_image_metadata(self, content: bytes) -> Dict[str, Any]:
        """Extract metadata from image."""
        try:
            image = Image.open(io.BytesIO(content))
            
            metadata = {
                "width": image.width,
                "height": image.height,
                "format": image.format,
                "mode": image.mode,
                "size_bytes": len(content)
            }
            
            # Extract EXIF data if available
            if hasattr(image, '_getexif') and image._getexif() is not None:
                exif_data = {}
                for tag_id, value in image._getexif().items():
                    tag = ExifTags.TAGS.get(tag_id, tag_id)
                    exif_data[tag] = value
                metadata["exif"] = exif_data
            
            return metadata
        except Exception as e:
            print(f"Error extracting image metadata: {e}")
            return {"error": str(e)}
    
    async def _extract_text_from_image(self, content: bytes) -> str:
        """Extract text from image using OCR."""
        try:
            # Convert bytes to PIL Image
            image = Image.open(io.BytesIO(content))
            
            # Convert to OpenCV format
            opencv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            
            # Preprocess image for better OCR
            processed_image = self._preprocess_image_for_ocr(opencv_image)
            
            # Extract text using Tesseract
            text = pytesseract.image_to_string(processed_image, config='--psm 6')
            
            return text.strip()
        except Exception as e:
            print(f"Error extracting text from image: {e}")
            return ""
    
    def _preprocess_image_for_ocr(self, image: np.ndarray) -> np.ndarray:
        """Preprocess image for better OCR results."""
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Apply Gaussian blur to reduce noise
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Apply threshold to get binary image
        _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Morphological operations to clean up the image
        kernel = np.ones((1, 1), np.uint8)
        cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        
        return cleaned
    
    def _create_text_chunks(self, text: str, filename: str) -> List[str]:
        """Create text chunks from OCR results."""
        # Simple chunking - split by sentences and group them
        sentences = text.split('. ')
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            if len(current_chunk + sentence) > settings.chunk_size:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence
            else:
                current_chunk += sentence + ". "
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks if chunks else [text]
    
    def _generate_image_description(self, metadata: Dict[str, Any]) -> str:
        """Generate a description for images without OCR text."""
        width = metadata.get("width", "unknown")
        height = metadata.get("height", "unknown")
        format_type = metadata.get("format", "unknown")
        
        return f"Image file ({format_type}) with dimensions {width}x{height} pixels. No text content detected in the image."
    
    def get_image_info(self, file: UploadFile) -> Dict[str, Any]:
        """Get information about the uploaded image."""
        file_extension = self._get_file_extension(file.filename)
        image_extensions = ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'webp']
        
        return {
            "filename": file.filename,
            "content_type": file.content_type,
            "size": file.size,
            "extension": file_extension,
            "is_image": file_extension in image_extensions,
            "max_size_allowed": self.max_image_size,
            "ocr_enabled": self.enable_ocr
        }


# Global image processor instance
image_processor = ImageProcessor()
