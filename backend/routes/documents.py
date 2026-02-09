"""Document management routes for SABIA API"""

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from typing import Dict, List
from datetime import datetime
import logging

from models import DocumentModel

router = APIRouter(prefix="/documents", tags=["Documents"])
logger = logging.getLogger(__name__)


def setup_document_routes(db, knowledge_collection, chroma_client, get_current_admin, extract_text_from_pdf):
    """Setup document routes with dependencies"""
    
    @router.post("")
    async def upload_document(file: UploadFile = File(...), doc_type: str = "methodology"):
        """Upload a single document to the knowledge base"""
        content = await file.read()
        text_content = content.decode('utf-8', errors='ignore')
        
        chunk_size = 1000
        chunks = [text_content[i:i+chunk_size] for i in range(0, len(text_content), chunk_size)]
        
        doc = DocumentModel(
            name=file.filename,
            doc_type=doc_type,
            content=text_content,
            chunks_count=len(chunks)
        )
        
        doc_dict = doc.model_dump()
        doc_dict['created_at'] = doc_dict['created_at'].isoformat()
        await db.documents.insert_one(doc_dict)
        
        ids = [f"{doc.id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [{"doc_id": doc.id, "doc_type": doc_type, "chunk_index": i} for i in range(len(chunks))]
        
        knowledge_collection.add(
            documents=chunks,
            ids=ids,
            metadatas=metadatas
        )
        
        return {
            "message": "Documento agregado a la base de conocimiento",
            "document_id": doc.id,
            "chunks_created": len(chunks)
        }

    @router.post("/batch")
    async def upload_multiple_documents(files: List[UploadFile] = File(...), doc_type: str = "methodology"):
        """Upload multiple documents to the knowledge base at once"""
        results = []
        total_chunks = 0
        errors = []
        
        for file in files:
            try:
                content = await file.read()
                filename_lower = file.filename.lower()
                
                if filename_lower.endswith('.pdf'):
                    text_content = extract_text_from_pdf(content)
                    if not text_content or len(text_content.strip()) < 100:
                        errors.append({
                            "filename": file.filename, 
                            "error": "No se pudo extraer texto del PDF. El archivo puede estar protegido, escaneado (imagen) o corrupto."
                        })
                        continue
                elif filename_lower.endswith(('.docx', '.doc')):
                    text_content = content.decode('utf-8', errors='ignore')
                else:
                    text_content = content.decode('utf-8', errors='ignore')
                
                if len(text_content.strip()) < 10:
                    errors.append({"filename": file.filename, "error": "Archivo vacío o sin contenido legible"})
                    continue
                
                chunk_size = 1500
                overlap = 200
                chunks = []
                
                paragraphs = text_content.split('\n\n')
                current_chunk = ""
                
                for para in paragraphs:
                    if len(current_chunk) + len(para) < chunk_size:
                        current_chunk += para + "\n\n"
                    else:
                        if len(current_chunk.strip()) > 50:
                            chunks.append(current_chunk.strip())
                        current_chunk = para + "\n\n"
                
                if len(current_chunk.strip()) > 50:
                    chunks.append(current_chunk.strip())
                
                if len(chunks) == 0:
                    for i in range(0, len(text_content), chunk_size - overlap):
                        chunk = text_content[i:i + chunk_size]
                        if len(chunk.strip()) > 50:
                            chunks.append(chunk)
                
                if not chunks:
                    errors.append({"filename": file.filename, "error": "No se pudieron generar fragmentos válidos"})
                    continue
                
                doc = DocumentModel(
                    name=file.filename,
                    doc_type=doc_type,
                    content=text_content[:10000],
                    chunks_count=len(chunks)
                )
                
                doc_dict = doc.model_dump()
                doc_dict['created_at'] = doc_dict['created_at'].isoformat()
                await db.documents.insert_one(doc_dict)
                
                chunks_to_store = [
                    {
                        "id": f"{doc.id}_chunk_{i}",
                        "doc_id": doc.id,
                        "doc_type": doc_type,
                        "filename": file.filename,
                        "chunk_index": i,
                        "content": chunk
                    }
                    for i, chunk in enumerate(chunks)
                ]
                if chunks_to_store:
                    await db.chunks.insert_many(chunks_to_store)
                
                ids = [f"{doc.id}_chunk_{i}" for i in range(len(chunks))]
                metadatas = [{"doc_id": doc.id, "doc_type": doc_type, "chunk_index": i, "filename": file.filename} for i in range(len(chunks))]
                
                knowledge_collection.add(
                    documents=chunks,
                    ids=ids,
                    metadatas=metadatas
                )
                
                total_chunks += len(chunks)
                results.append({
                    "filename": file.filename,
                    "document_id": doc.id,
                    "chunks_created": len(chunks),
                    "content_length": len(text_content),
                    "status": "success"
                })
                
                logger.info(f"Document uploaded: {file.filename} - {len(chunks)} chunks, {len(text_content)} chars")
                
            except Exception as e:
                logger.error(f"Error processing file {file.filename}: {e}")
                errors.append({"filename": file.filename, "error": str(e)})
        
        return {
            "message": f"{len(results)} documento(s) agregado(s) a la base de conocimiento",
            "total_documents": len(results),
            "total_chunks": total_chunks,
            "documents": results,
            "errors": errors if errors else None
        }

    @router.get("")
    async def list_documents():
        docs = await db.documents.find({}, {"_id": 0, "content": 0}).to_list(100)
        for doc in docs:
            if isinstance(doc.get('created_at'), str):
                doc['created_at'] = datetime.fromisoformat(doc['created_at'])
        return docs

    @router.get("/status")
    async def get_documents_status():
        """Get status of the knowledge base and documents"""
        docs_count = await db.documents.count_documents({})
        chunks_count = await db.chunks.count_documents({})
        chromadb_count = knowledge_collection.count()
        
        corrupted_docs = []
        docs = await db.documents.find({}, {"_id": 0, "id": 1, "name": 1, "content": 1}).to_list(100)
        for doc in docs:
            content = doc.get('content', '')
            if content.startswith('%PDF') or content.startswith('PK'):
                corrupted_docs.append(doc.get('name', 'unknown'))
        
        return {
            "total_documents": docs_count,
            "total_chunks_in_db": chunks_count,
            "total_chunks_in_memory": chromadb_count,
            "corrupted_documents": corrupted_docs,
            "needs_reupload": len(corrupted_docs) > 0 and chunks_count == 0,
            "status": "healthy" if chromadb_count > 0 else "needs_documents"
        }

    @router.delete("/clear-all")
    async def clear_all_documents(current_admin: Dict = Depends(get_current_admin)):
        """Clear all documents and chunks to allow fresh upload"""
        nonlocal knowledge_collection
        
        await db.documents.delete_many({})
        await db.chunks.delete_many({})
        
        try:
            chroma_client.delete_collection("knowledge_base")
        except:
            pass
        
        knowledge_collection = chroma_client.create_collection(
            name="knowledge_base",
            metadata={"description": "Base de conocimiento para SABIA"}
        )
        
        return {"message": "Todos los documentos y chunks han sido eliminados. Puede volver a subir los documentos."}

    @router.delete("/{doc_id}")
    async def delete_document(doc_id: str):
        result = await db.documents.delete_one({"id": doc_id})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Documento no encontrado")
        
        await db.chunks.delete_many({"doc_id": doc_id})
        
        try:
            existing_ids = knowledge_collection.get(where={"doc_id": doc_id})
            if existing_ids and existing_ids['ids']:
                knowledge_collection.delete(ids=existing_ids['ids'])
        except:
            pass
        
        return {"message": "Documento eliminado"}
    
    return router
