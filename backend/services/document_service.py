"""
Document processing service for handling file uploads, text extraction, and chunking.
"""
import os
import uuid
import aiofiles
import logging
from typing import List, Dict, Any, Optional, BinaryIO
from datetime import datetime
from pathlib import Path
import hashlib

# Document processing imports
import pypdf
from docx import Document as DocxDocument
import markdown
from io import BytesIO

# FastAPI imports
from fastapi import UploadFile, HTTPException

# Internal imports
from pydantic import BaseModel
from database.models import DocumentModel, SessionLocal
from services.vector_service import vector_service
from services.config_service import ConfigService
from services.llm_service import LLMService

logger = logging.getLogger(__name__)


class DocumentMetadata(BaseModel):
    """Document metadata model"""
    id: str
    filename: str
    file_type: str
    size: int
    upload_date: datetime
    chunk_count: int
    status: str  # processing, ready, error
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class DocumentChunk(BaseModel):
    """Document chunk model"""
    content: str
    metadata: Dict[str, Any]
    chunk_index: int


class DocumentProcessingError(Exception):
    """Custom exception for document processing errors"""
    pass


class DocumentService:
    """Service for document upload, processing, and management"""
    
    def __init__(self, upload_directory: str = "./uploads"):
        """Initialize document service"""
        self.upload_directory = Path(upload_directory)
        self.upload_directory.mkdir(exist_ok=True)
        self.supported_formats = {'.pdf', '.docx', '.txt', '.md'}
        self.chunk_size = 1000  # characters per chunk
        self.chunk_overlap = 200  # overlap between chunks
        self._llm_service = None
    
    async def upload_document(self, file: UploadFile) -> DocumentMetadata:
        """Upload and process a document"""
        try:
            # Validate file type
            file_extension = Path(file.filename).suffix.lower()
            if file_extension not in self.supported_formats:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported file format. Supported formats: {', '.join(self.supported_formats)}"
                )
            
            # Generate unique document ID
            document_id = str(uuid.uuid4())
            
            # Save file to disk
            file_path = self.upload_directory / f"{document_id}_{file.filename}"
            
            async with aiofiles.open(file_path, 'wb') as f:
                content = await file.read()
                await f.write(content)
            
            # Create document record in database
            db_document = DocumentModel(
                id=document_id,
                filename=file.filename,
                file_type=file_extension,
                size=len(content),
                status="processing"
            )
            
            # Save to database
            with SessionLocal() as db:
                db.add(db_document)
                db.commit()
                db.refresh(db_document)
            
            # Process document asynchronously
            try:
                await self._process_document(document_id, file_path, file_extension)
                
                # Update status to ready
                with SessionLocal() as db:
                    db_doc = db.query(DocumentModel).filter(DocumentModel.id == document_id).first()
                    if db_doc:
                        db_doc.status = "ready"
                        db.commit()
                        db.refresh(db_doc)
                
            except Exception as e:
                logger.error(f"Error processing document {document_id}: {e}")
                
                # Update status to error
                with SessionLocal() as db:
                    db_doc = db.query(DocumentModel).filter(DocumentModel.id == document_id).first()
                    if db_doc:
                        db_doc.status = "error"
                        db_doc.error_message = str(e)
                        db.commit()
                        db.refresh(db_doc)
                
                raise DocumentProcessingError(f"Failed to process document: {e}")
            
            # Return document metadata
            return self._db_to_metadata(db_document)
            
        except Exception as e:
            logger.error(f"Error uploading document: {e}")
            raise
    
    async def _process_document(self, document_id: str, file_path: Path, file_extension: str):
        """Process document: extract text, chunk, and store in vector database"""
        try:
            # Extract text from document
            text_content = await self._extract_text(file_path, file_extension)
            
            if not text_content.strip():
                raise DocumentProcessingError("No text content found in document")
            
            # Create chunks
            chunks = self._create_chunks(text_content)
            
            if not chunks:
                raise DocumentProcessingError("No chunks created from document")
            
            # Generate embeddings for chunks
            chunk_texts = [chunk.content for chunk in chunks]
            embeddings = await self._generate_embeddings(chunk_texts)
            
            # Prepare metadata for vector storage
            metadata_list = []
            for chunk in chunks:
                metadata_list.append({
                    **chunk.metadata,
                    "filename": file_path.name,
                    "file_type": file_extension
                })
            
            # Store in vector database
            await vector_service.add_document_chunks(
                document_id=document_id,
                chunks=chunk_texts,
                embeddings=embeddings,
                metadata_list=metadata_list
            )
            
            # Update chunk count in database
            with SessionLocal() as db:
                db_doc = db.query(DocumentModel).filter(DocumentModel.id == document_id).first()
                if db_doc:
                    db_doc.chunk_count = len(chunks)
                    db.commit()
            
            logger.info(f"Successfully processed document {document_id} with {len(chunks)} chunks")
            
        except Exception as e:
            logger.error(f"Error processing document {document_id}: {e}")
            raise
    
    async def _extract_text(self, file_path: Path, file_extension: str) -> str:
        """Extract text content from different file formats"""
        try:
            if file_extension == '.pdf':
                return await self._extract_pdf_text(file_path)
            elif file_extension == '.docx':
                return await self._extract_docx_text(file_path)
            elif file_extension == '.txt':
                return await self._extract_txt_text(file_path)
            elif file_extension == '.md':
                return await self._extract_md_text(file_path)
            else:
                raise DocumentProcessingError(f"Unsupported file format: {file_extension}")
                
        except Exception as e:
            logger.error(f"Error extracting text from {file_path}: {e}")
            raise DocumentProcessingError(f"Failed to extract text: {e}")
    
    async def _extract_pdf_text(self, file_path: Path) -> str:
        """Extract text from PDF file"""
        text_content = ""
        
        with open(file_path, 'rb') as file:
            pdf_reader = pypdf.PdfReader(file)
            
            for page_num, page in enumerate(pdf_reader.pages):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        text_content += f"\n--- Page {page_num + 1} ---\n"
                        text_content += page_text
                except Exception as e:
                    logger.warning(f"Error extracting text from page {page_num + 1}: {e}")
                    continue
        
        return text_content
    
    async def _extract_docx_text(self, file_path: Path) -> str:
        """Extract text from DOCX file"""
        doc = DocxDocument(file_path)
        text_content = ""
        
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_content += paragraph.text + "\n"
        
        return text_content
    
    async def _extract_txt_text(self, file_path: Path) -> str:
        """Extract text from TXT file"""
        async with aiofiles.open(file_path, 'r', encoding='utf-8') as file:
            return await file.read()
    
    async def _extract_md_text(self, file_path: Path) -> str:
        """Extract text from Markdown file"""
        async with aiofiles.open(file_path, 'r', encoding='utf-8') as file:
            md_content = await file.read()
            
        # Convert markdown to plain text (remove markdown formatting)
        html = markdown.markdown(md_content)
        # Simple HTML tag removal (for basic conversion)
        import re
        text = re.sub('<[^<]+?>', '', html)
        return text
    
    def _create_chunks(self, text: str) -> List[DocumentChunk]:
        """Create overlapping chunks from text content"""
        chunks = []
        
        # Split text into sentences for better chunking
        sentences = self._split_into_sentences(text)
        
        current_chunk = ""
        current_size = 0
        chunk_index = 0
        
        for sentence in sentences:
            sentence_size = len(sentence)
            
            # If adding this sentence would exceed chunk size, create a new chunk
            if current_size + sentence_size > self.chunk_size and current_chunk:
                chunks.append(DocumentChunk(
                    content=current_chunk.strip(),
                    metadata={
                        "chunk_index": chunk_index,
                        "char_count": len(current_chunk.strip())
                    },
                    chunk_index=chunk_index
                ))
                
                # Start new chunk with overlap
                overlap_text = self._get_overlap_text(current_chunk, self.chunk_overlap)
                current_chunk = overlap_text + " " + sentence
                current_size = len(current_chunk)
                chunk_index += 1
            else:
                current_chunk += " " + sentence if current_chunk else sentence
                current_size += sentence_size
        
        # Add the last chunk if it has content
        if current_chunk.strip():
            chunks.append(DocumentChunk(
                content=current_chunk.strip(),
                metadata={
                    "chunk_index": chunk_index,
                    "char_count": len(current_chunk.strip())
                },
                chunk_index=chunk_index
            ))
        
        return chunks
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        import re
        
        # Simple sentence splitting (can be improved with more sophisticated NLP)
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _get_overlap_text(self, text: str, overlap_size: int) -> str:
        """Get the last part of text for overlap"""
        if len(text) <= overlap_size:
            return text
        return text[-overlap_size:]
    
    async def _get_llm_service(self) -> LLMService:
        """Get or create LLM service instance"""
        if not self._llm_service:
            config_service = ConfigService()
            llm_config = config_service.get_llm_config()
            if not llm_config or not llm_config.api_key:
                raise DocumentProcessingError("LLM configuration not found or incomplete")
            self._llm_service = LLMService(llm_config)
        return self._llm_service
    
    async def _generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for text chunks using LLM service"""
        try:
            llm_service = await self._get_llm_service()
            embeddings = []
            
            for text in texts:
                # Use OpenAI embeddings API
                embedding = await llm_service.generate_embedding(text)
                embeddings.append(embedding)
            
            return embeddings
            
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            raise DocumentProcessingError(f"Failed to generate embeddings: {e}")
    
    async def get_document(self, document_id: str) -> Optional[DocumentMetadata]:
        """Get document metadata by ID"""
        with SessionLocal() as db:
            db_doc = db.query(DocumentModel).filter(DocumentModel.id == document_id).first()
            if db_doc:
                return self._db_to_metadata(db_doc)
            return None
    
    async def list_documents(self) -> List[DocumentMetadata]:
        """List all documents"""
        with SessionLocal() as db:
            db_docs = db.query(DocumentModel).all()
            return [self._db_to_metadata(doc) for doc in db_docs]
    
    async def delete_document(self, document_id: str) -> bool:
        """Delete document and its chunks"""
        try:
            # Delete from vector database
            deleted_chunks = await vector_service.delete_document_chunks(document_id)
            
            # Delete from SQL database
            with SessionLocal() as db:
                db_doc = db.query(DocumentModel).filter(DocumentModel.id == document_id).first()
                if db_doc:
                    # Delete physical file
                    file_pattern = f"{document_id}_*"
                    for file_path in self.upload_directory.glob(file_pattern):
                        try:
                            file_path.unlink()
                        except Exception as e:
                            logger.warning(f"Could not delete file {file_path}: {e}")
                    
                    db.delete(db_doc)
                    db.commit()
                    
                    logger.info(f"Deleted document {document_id} with {deleted_chunks} chunks")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error deleting document {document_id}: {e}")
            raise
    
    def _db_to_metadata(self, db_doc: DocumentModel) -> DocumentMetadata:
        """Convert database model to metadata model"""
        return DocumentMetadata(
            id=db_doc.id,
            filename=db_doc.filename,
            file_type=db_doc.file_type,
            size=db_doc.size,
            upload_date=db_doc.upload_date,
            chunk_count=db_doc.chunk_count,
            status=db_doc.status,
            error_message=db_doc.error_message,
            metadata=db_doc.get_metadata()
        )


# Global document service instance
document_service = DocumentService()