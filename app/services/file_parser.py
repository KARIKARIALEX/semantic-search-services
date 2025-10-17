"""File parsing utilities for extracting text from various file formats."""

import io
import os
from typing import List, Dict, Any, Optional
import aiofiles
from fastapi import UploadFile, HTTPException

# Import file parsing libraries
import fitz  # PyMuPDF for PDF
from docx import Document  # python-docx for DOCX
from pptx import Presentation  # python-pptx for PPTX
from openpyxl import load_workbook  # openpyxl for Excel
import csv  # Built-in CSV parser
import tiktoken

from app.core.config import settings
from app.models.models import DocumentChunk
from app.services.image_processor import image_processor


class FileParser:
    """Handles parsing of various file formats."""
    
    def __init__(self):
        self.tokenizer = tiktoken.get_encoding("cl100k_base")
        self.max_file_size = settings.max_file_size
        self.allowed_types = settings.allowed_file_types
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap
    
    async def validate_file(self, file: UploadFile) -> None:
        """Validate uploaded file."""
        # Check file size
        if file.size and file.size > self.max_file_size:
            raise HTTPException(
                status_code=413,
                detail=f"File size ({file.size} bytes) exceeds maximum allowed size ({self.max_file_size} bytes)"
            )
        
        # Check file extension
        file_extension = self._get_file_extension(file.filename)
        if file_extension not in self.allowed_types:
            raise HTTPException(
                status_code=400,
                detail=f"File type '{file_extension}' not allowed. Allowed types: {', '.join(self.allowed_types)}"
            )
    
    def _get_file_extension(self, filename: str) -> str:
        """Extract file extension from filename."""
        return filename.lower().split('.')[-1] if '.' in filename else ''
    
    async def parse_file(self, file: UploadFile, index_name: str = None, user_id: str = None) -> List[DocumentChunk]:
        """Parse uploaded file and extract text chunks."""
        await self.validate_file(file)
        
        file_extension = self._get_file_extension(file.filename)
        
        # Check if it's an image file
        image_extensions = ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'webp']
        if file_extension in image_extensions:
            if not index_name or not user_id:
                raise HTTPException(
                    status_code=400,
                    detail="Index name and user ID are required for image processing"
                )
            return await image_processor.process_image(file, index_name, user_id)
        
        # Read file content for non-image files
        content = await file.read()
        
        # Parse based on file type
        if file_extension == 'pdf':
            text = await self._parse_pdf(content)
        elif file_extension == 'docx':
            text = await self._parse_docx(content)
        elif file_extension == 'pptx':
            text = await self._parse_pptx(content)
        elif file_extension in ['xlsx', 'xls']:
            text = await self._parse_excel(content)
        elif file_extension == 'csv':
            text = await self._parse_csv(content)
        elif file_extension in ['txt', 'md']:
            text = await self._parse_text(content)
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {file_extension}"
            )
        
        # Clean and chunk the text
        cleaned_text = self._clean_text(text)
        chunks = self._create_chunks(cleaned_text, file.filename)
        
        return chunks
    
    async def _parse_pdf(self, content: bytes) -> str:
        """Parse PDF file content."""
        try:
            doc = fitz.open(stream=content, filetype="pdf")
            text_parts = []
            
            for page_num in range(doc.page_count):
                page = doc[page_num]
                text = page.get_text()
                if text.strip():
                    text_parts.append(f"Page {page_num + 1}:\n{text}")
            
            doc.close()
            return "\n\n".join(text_parts)
        
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Error parsing PDF: {str(e)}"
            )
    
    async def _parse_docx(self, content: bytes) -> str:
        """Parse DOCX file content."""
        try:
            doc = Document(io.BytesIO(content))
            text_parts = []
            
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text)
            
            # Also extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        text_parts.append(" | ".join(row_text))
            
            return "\n".join(text_parts)
        
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Error parsing DOCX: {str(e)}"
            )
    
    async def _parse_pptx(self, content: bytes) -> str:
        """Parse PPTX file content."""
        try:
            prs = Presentation(io.BytesIO(content))
            text_parts = []
            
            for slide_num, slide in enumerate(prs.slides, 1):
                slide_text = []
                
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_text.append(shape.text.strip())
                
                if slide_text:
                    text_parts.append(f"Slide {slide_num}:\n" + "\n".join(slide_text))
            
            return "\n\n".join(text_parts)
        
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Error parsing PPTX: {str(e)}"
            )
    
    async def _parse_excel(self, content: bytes) -> str:
        """Parse Excel file content."""
        try:
            workbook = load_workbook(io.BytesIO(content), data_only=True)
            text_parts = []
            
            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                sheet_text = [f"Sheet: {sheet_name}"]
                
                # Get the used range of the sheet
                max_row = sheet.max_row
                max_col = sheet.max_column
                
                if max_row > 0 and max_col > 0:
                    # Extract data row by row
                    for row_num in range(1, max_row + 1):
                        row_data = []
                        for col_num in range(1, max_col + 1):
                            cell = sheet.cell(row=row_num, column=col_num)
                            if cell.value is not None:
                                # Convert cell value to string and clean it
                                cell_value = str(cell.value).strip()
                                if cell_value:
                                    row_data.append(cell_value)
                        
                        if row_data:
                            # Join row data with tabs for better readability
                            sheet_text.append("\t".join(row_data))
                
                if len(sheet_text) > 1:  # More than just the sheet name
                    text_parts.append("\n".join(sheet_text))
            
            workbook.close()
            return "\n\n".join(text_parts)
        
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Error parsing Excel file: {str(e)}"
            )
    
    async def _parse_csv(self, content: bytes) -> str:
        """Parse CSV file content."""
        try:
            # Decode the content to string
            try:
                text_content = content.decode('utf-8')
            except UnicodeDecodeError:
                # Try with different encodings
                try:
                    text_content = content.decode('latin-1')
                except UnicodeDecodeError:
                    text_content = content.decode('utf-8', errors='ignore')
            
            # Create a StringIO object to read the CSV
            csv_reader = csv.reader(io.StringIO(text_content))
            rows = list(csv_reader)
            
            if not rows:
                return ""
            
            text_parts = []
            
            # Check if first row looks like headers
            has_headers = False
            if len(rows) > 1:
                # Simple heuristic: if first row contains mostly non-numeric values, treat as headers
                first_row = rows[0]
                non_numeric_count = sum(1 for cell in first_row if not cell.replace('.', '').replace('-', '').isdigit())
                has_headers = non_numeric_count > len(first_row) / 2
            
            # Process rows
            for i, row in enumerate(rows):
                if not row or all(not cell.strip() for cell in row):
                    continue  # Skip empty rows
                
                if has_headers and i == 0:
                    # Format header row
                    text_parts.append(f"Headers: {' | '.join(cell.strip() for cell in row if cell.strip())}")
                else:
                    # Format data row
                    row_data = []
                    for cell in row:
                        cell_value = cell.strip()
                        if cell_value:
                            row_data.append(cell_value)
                    
                    if row_data:
                        if has_headers:
                            text_parts.append(f"Row {i}: {' | '.join(row_data)}")
                        else:
                            text_parts.append(f"Row {i + 1}: {' | '.join(row_data)}")
            
            return "\n".join(text_parts)
        
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Error parsing CSV file: {str(e)}"
            )
    
    async def _parse_text(self, content: bytes) -> str:
        """Parse text file content."""
        try:
            # Try to decode as UTF-8 first
            try:
                return content.decode('utf-8')
            except UnicodeDecodeError:
                # Fallback to latin-1
                return content.decode('latin-1')
        
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Error parsing text file: {str(e)}"
            )
    
    def _clean_text(self, text: str) -> str:
        """Clean extracted text."""
        # Remove excessive whitespace
        import re
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters that might interfere with processing
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)
        
        return text.strip()
    
    def _create_chunks(self, text: str, filename: str) -> List[DocumentChunk]:
        """Create text chunks from the full text."""
        if not text.strip():
            return []
        
        # Tokenize the text
        tokens = self.tokenizer.encode(text)
        
        chunks = []
        chunk_index = 0
        
        for i in range(0, len(tokens), self.chunk_size - self.chunk_overlap):
            # Extract chunk tokens
            chunk_tokens = tokens[i:i + self.chunk_size]
            
            # Decode tokens back to text
            chunk_text = self.tokenizer.decode(chunk_tokens)
            
            if chunk_text.strip():
                # Create metadata for the chunk
                metadata = {
                    "filename": filename,
                    "chunk_start": i,
                    "chunk_end": min(i + self.chunk_size, len(tokens)),
                    "token_count": len(chunk_tokens),
                    "char_count": len(chunk_text)
                }
                
                chunks.append(DocumentChunk(
                    content=chunk_text.strip(),
                    metadata=metadata,
                    chunk_index=chunk_index
                ))
                
                chunk_index += 1
        
        return chunks
    
    def parse_text(
        self, 
        text: str, 
        chunk_size: Optional[int] = None, 
        chunk_overlap: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Parse and chunk text content directly."""
        if not text or not text.strip():
            return []
        
        # Use provided parameters or defaults
        size = chunk_size or self.chunk_size
        overlap = chunk_overlap or self.chunk_overlap
        
        # Tokenize the text
        tokens = self.tokenizer.encode(text)
        
        if not tokens:
            return []
        
        chunks = []
        chunk_index = 0
        
        for i in range(0, len(tokens), size - overlap):
            chunk_tokens = tokens[i:i + size]
            chunk_text = self.tokenizer.decode(chunk_tokens)
            
            if chunk_text.strip():
                chunk_metadata = {
                    "source": "text_input",
                    "chunk_start": i,
                    "chunk_end": min(i + size, len(tokens)),
                    "token_count": len(chunk_tokens),
                    "char_count": len(chunk_text),
                    **(metadata or {})
                }
                
                chunks.append({
                    "content": chunk_text.strip(),
                    "metadata": chunk_metadata,
                    "chunk_index": chunk_index
                })
                
                chunk_index += 1
        
        return chunks
    
    def get_file_info(self, file: UploadFile) -> Dict[str, Any]:
        """Get information about the uploaded file."""
        file_extension = self._get_file_extension(file.filename)
        
        return {
            "filename": file.filename,
            "content_type": file.content_type,
            "size": file.size,
            "extension": file_extension,
            "is_allowed": file_extension in self.allowed_types,
            "max_size_allowed": self.max_file_size
        }
    
    async def test_csv_parsing(self, csv_content: str) -> str:
        """Test CSV parsing with sample content."""
        try:
            content_bytes = csv_content.encode('utf-8')
            return await self._parse_csv(content_bytes)
        except Exception as e:
            return f"Error parsing CSV: {str(e)}"


# Global file parser instance
file_parser = FileParser()

