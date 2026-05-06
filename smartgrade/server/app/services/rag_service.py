import chromadb
from chromadb.config import Settings
from typing import List, Dict
import logging
import re
from app.config import settings as app_settings

logger = logging.getLogger(__name__)


class RAGService:
    """Service for managing exam context using ChromaDB for RAG"""
    
    def __init__(self):
        try:
            # Initialize ChromaDB with persistence
            self.client = chromadb.Client(Settings(
                persist_directory=app_settings.chroma_persist_directory,
                anonymized_telemetry=False
            ))
            logger.info("ChromaDB client initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing ChromaDB client: {e}")
            raise
    
    def _sanitize_collection_name(self, name: str) -> str:
        """
        Sanitize collection name to meet ChromaDB requirements:
        - 3-512 characters
        - Only [a-zA-Z0-9._-]
        - Start and end with alphanumeric
        """
        # Replace spaces with underscores
        name = name.replace(" ", "_")
        # Remove any characters not in the allowed set
        name = re.sub(r'[^a-zA-Z0-9._-]', '', name)
        # Ensure it starts and ends with alphanumeric
        name = re.sub(r'^[^a-zA-Z0-9]+', '', name)
        name = re.sub(r'[^a-zA-Z0-9]+$', '', name)
        # Truncate to 512 characters if necessary
        name = name[:512]
        # Ensure minimum length
        if len(name) < 3:
            name = name + "_collection"
        return name
    
    async def ingest_exam_context(
        self, 
        exam_id: str, 
        student_id: str,
        ocr_text: str,
        answer_key: str,
        grading_result: Dict
    ) -> None:
        """
        Ingest exam context into ChromaDB for RAG
        
        Args:
            exam_id: Unique exam identifier
            student_id: Student identifier
            ocr_text: OCR extracted text
            answer_key: Model answers
            grading_result: Grading results with feedback
        """
        try:
            # Sanitize exam_id and student_id for ChromaDB collection name
            collection_name = f"exam_{exam_id}_student_{student_id}"
            collection_name = self._sanitize_collection_name(collection_name)
            
            logger.info(f"Creating/using collection: {collection_name}")
            
            # Get or create collection
            collection = self.client.get_or_create_collection(
                name=collection_name,
                metadata={"exam_id": exam_id, "student_id": student_id}
            )
            
            # Prepare documents for ingestion
            documents = []
            metadatas = []
            ids = []
            
            # 1. Add answer key
            documents.append(answer_key)
            metadatas.append({"type": "answer_key", "source": "teacher"})
            ids.append(f"{collection_name}_answer_key")
            
            # 2. Add student's answers (chunked by questions if available)
            if grading_result.get("corrections"):
                for idx, correction in enumerate(grading_result["corrections"]):
                    doc = f"Question {correction['question_number']}:\n"
                    doc += f"Student Answer: {correction['student_answer']}\n"
                    doc += f"Model Answer: {correction['model_answer']}\n"
                    doc += f"Marks: {correction['marks_obtained']}/{correction['max_marks']}\n"
                    doc += f"Feedback: {correction['feedback']}"
                    
                    documents.append(doc)
                    metadatas.append({
                        "type": "question_correction",
                        "question_number": correction['question_number'],
                        "marks": f"{correction['marks_obtained']}/{correction['max_marks']}"
                    })
                    ids.append(f"{collection_name}_q{idx+1}")
            else:
                # Fallback: add entire OCR text as single document
                documents.append(ocr_text)
                metadatas.append({"type": "student_answers", "source": "ocr"})
                ids.append(f"{collection_name}_ocr_full")
            
            # 3. Add overall feedback
            overall_feedback = f"Overall Score: {grading_result['score']}/{grading_result.get('total_marks', 100)}\n"
            overall_feedback += f"Grade: {grading_result.get('grade', 'N/A')}\n"
            overall_feedback += f"General Feedback: {grading_result['feedback']}"
            
            documents.append(overall_feedback)
            metadatas.append({"type": "overall_feedback"})
            ids.append(f"{collection_name}_feedback")
            
            # Add to collection
            collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"Ingested {len(documents)} documents for exam {exam_id}, student {student_id}")
            
        except Exception as e:
            logger.error(f"Error ingesting exam context: {e}")
            raise
    
    async def retrieve_context(
        self, 
        exam_id: str, 
        student_id: str,
        query: str, 
        n_results: int = 5
    ) -> str:
        """
        Retrieve relevant context for a query
        
        Args:
            exam_id: Exam identifier
            student_id: Student identifier
            query: Search query
            n_results: Number of results to retrieve
            
        Returns:
            str: Retrieved context
        """
        try:
            collection_name = f"exam_{exam_id}_student_{student_id}"
            collection_name = self._sanitize_collection_name(collection_name)
            
            try:
                collection = self.client.get_collection(name=collection_name)
            except Exception:
                logger.warning(f"Collection {collection_name} not found")
                return "No context available for this exam."
            
            # Query the collection
            results = collection.query(
                query_texts=[query],
                n_results=n_results
            )
            
            # Combine retrieved documents
            context_parts = []
            if results['documents'] and results['documents'][0]:
                for doc, metadata in zip(results['documents'][0], results['metadatas'][0]):
                    context_parts.append(f"[{metadata.get('type', 'context')}]\n{doc}\n")
            
            context = "\n---\n".join(context_parts) if context_parts else "No relevant context found."
            
            logger.info(f"Retrieved {len(context_parts)} context chunks for query")
            return context
            
        except Exception as e:
            logger.error(f"Error retrieving context: {e}")
            raise
    
    async def delete_exam_context(self, exam_id: str, student_id: str) -> None:
        """Delete exam context from ChromaDB"""
        try:
            collection_name = f"exam_{exam_id}_student_{student_id}"
            self.client.delete_collection(name=collection_name)
            logger.info(f"Deleted collection {collection_name}")
        except Exception as e:
            logger.error(f"Error deleting exam context: {e}")
            # Don't raise - deletion failure shouldn't break the flow


# Global RAG service instance
rag_service = RAGService()
