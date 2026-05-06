import logging
from typing import List, Dict
from PyPDF2 import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from io import BytesIO
from app.services.gemini_embeddings import GeminiEmbeddings


logger = logging.getLogger(__name__)


class PDFProcessorService:
    """Service to process PDFs with FAISS embeddings and extract question contexts"""
    
    def __init__(self):
        self.embeddings_model = GeminiEmbeddings(
            model="gemini-embedding-2",
        )
        logger.info("PDFProcessorService initialized")
    
    def get_pdf_text(self, pdf_content: bytes) -> str:
        """Extract text from PDF bytes"""
        text = ""
        pdf_reader = PdfReader(BytesIO(pdf_content))
        for page in pdf_reader.pages:
            text += page.extract_text() or ""
        return text
    
    def get_text_chunks(self, text: str) -> List[str]:
        """Split text into chunks for embedding"""
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=100
        )
        return text_splitter.split_text(text)
    
    def create_vector_store(self, text_chunks: List[str], job_id: str) -> str:
        """Create FAISS vector store from text chunks"""
        vector_store = FAISS.from_texts(text_chunks, embedding=self.embeddings_model)
        
        # Save separate index per job
        save_path = f"faiss_index_{job_id}"
        vector_store.save_local(save_path)
        return save_path
    
    def get_context(self, question: str, job_id: str) -> str:
        """Get relevant context for a question from FAISS index"""
        try:
            index_path = f"faiss_index_{job_id}"
            vector_store = FAISS.load_local(
                index_path, 
                self.embeddings_model, 
                allow_dangerous_deserialization=True
            )
            docs = vector_store.similarity_search(question, k=2)
            context = "\n".join([doc.page_content for doc in docs])
            return context
        except Exception as e:
            logger.error(f"Error getting context for question: {e}")
            return ""
    
    async def process_pdf_with_questions(
        self, 
        pdf_content: bytes, 
        questions: List[str], 
        job_id: str
    ) -> List[Dict[str, str]]:
        """
        Process PDF and extract context for each question
        Returns list of {question, context} dicts
        """
        try:
            logger.info(f"Processing PDF for job {job_id}")
            
            # Extract text from PDF
            extracted_text = self.get_pdf_text(pdf_content)
            if not extracted_text.strip():
                raise ValueError("No text extracted from PDF")
            
            # Split into chunks
            text_chunks = self.get_text_chunks(extracted_text)
            logger.info(f"Created {len(text_chunks)} text chunks")
            
            # Create vector store
            self.create_vector_store(text_chunks, job_id)
            logger.info(f"Created vector store for job {job_id}")
            
            # Get context for each question
            questions_and_contexts = []
            for question in questions:
                context = self.get_context(question, job_id)
                questions_and_contexts.append({
                    "question": question,
                    "context": context
                })
            
            logger.info(f"Extracted contexts for {len(questions)} questions")
            return questions_and_contexts
            
        except Exception as e:
            logger.error(f"Error processing PDF for job {job_id}: {e}")
            raise


# Global service instance
pdf_processor_service = PDFProcessorService()
