from fastapi import APIRouter, HTTPException, status, Depends, UploadFile, File, Form, BackgroundTasks
from typing import List, Optional, Dict
import logging
from datetime import datetime
from io import BytesIO
from PyPDF2 import PdfReader
import uuid
import json as json_lib

from app.models import ExamCreate, Exam, User, UserRole, Submission
from app.routes.auth import get_current_user
from app.services.db_service import get_database, save_file_to_gridfs
from app.services.ocr_service import ocr_service
from app.services.llm_service import llm_service
from app.services.rag_service import rag_service
from app.services.pdf_processor_service import pdf_processor_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/teacher", tags=["Teacher"])


def require_teacher(current_user: User = Depends(get_current_user)) -> User:
    """Dependency to ensure user is a teacher"""
    if current_user.role != UserRole.TEACHER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only teachers can access this endpoint"
        )
    return current_user


@router.post("/exam", response_model=Exam)
async def create_exam(
    background_tasks: BackgroundTasks,
    subject: str = Form(...),
    topic: str = Form(...),
    class_name: str = Form(...),
    num_questions: int = Form(...),
    questions: str = Form(...),  # JSON stringified array of questions
    pdf_file: UploadFile = File(...),
    current_user: User = Depends(require_teacher),
    db=Depends(get_database)
):
    """
    Create a new exam with questions and PDF reference material
    Background processing will extract context for each question using FAISS
    
    - subject: Exam subject
    - topic: Exam topic
    - class_name: Target class
    - num_questions: Number of questions
    - questions: JSON array of question texts
    - pdf_file: Reference material PDF
    """
    try:
        # Parse questions from JSON string
        import json
        try:
            questions_list = json.loads(questions)
            if not isinstance(questions_list, list):
                raise ValueError("Questions must be an array")
            if len(questions_list) != num_questions:
                raise ValueError(f"Expected {num_questions} questions, got {len(questions_list)}")
        except json.JSONDecodeError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid questions format. Must be a valid JSON array."
            )
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        
        # Validate PDF file
        if not pdf_file.filename.endswith('.pdf'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Reference material must be a PDF file"
            )
        
        # Read PDF content
        pdf_content = await pdf_file.read()
        
        # Extract text from PDF reference material
        try:
            pdf_reader = PdfReader(BytesIO(pdf_content))
            reference_text = ""
            for page in pdf_reader.pages:
                reference_text += page.extract_text() + "\n"
            
            if not reference_text.strip():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Could not extract text from PDF. Please ensure the PDF contains readable text."
                )
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to process PDF file. Please ensure it's a valid PDF."
            )
        
        # Generate exam ID and job ID
        exam_id = f"exam_{subject}_{class_name}_{datetime.utcnow().timestamp()}"
        processing_job_id = str(uuid.uuid4())
        
        # Save PDF to GridFS
        pdf_file_id = await save_file_to_gridfs(
            pdf_content,
            pdf_file.filename,
            metadata={
                "exam_id": exam_id,
                "teacher_id": current_user.id,
                "content_type": "application/pdf",
                "type": "reference_material"
            }
        )
        
        # Create exam document
        exam_doc = {
            "_id": exam_id,
            "subject": subject,
            "topic": topic,
            "class_name": class_name,
            "num_questions": num_questions,
            "questions": questions_list,
            "reference_material": reference_text,
            "pdf_file_id": pdf_file_id,
            "processing_job_id": processing_job_id,
            "processing_status": "queued",
            "questions_and_contexts": None,
            "teacher_id": current_user.id,
            "created_at": datetime.utcnow()
        }
        
        await db.exams.insert_one(exam_doc)
        
        logger.info(f"Teacher {current_user.id} created exam: {exam_id} with {num_questions} questions")
        
        # Start background processing
        background_tasks.add_task(
            process_pdf_background,
            pdf_content=pdf_content,
            questions=questions_list,
            job_id=processing_job_id,
            exam_id=exam_id,
            db=db
        )
        
        return Exam(
            id=exam_doc["_id"],
            subject=exam_doc["subject"],
            topic=exam_doc["topic"],
            class_name=exam_doc["class_name"],
            num_questions=exam_doc["num_questions"],
            questions=exam_doc["questions"],
            reference_material=exam_doc["reference_material"],
            pdf_file_id=exam_doc["pdf_file_id"],
            processing_job_id=exam_doc["processing_job_id"],
            processing_status=exam_doc["processing_status"],
            questions_and_contexts=exam_doc.get("questions_and_contexts"),
            teacher_id=exam_doc["teacher_id"],
            created_at=exam_doc["created_at"]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating exam: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create exam: {str(e)}"
        )


async def process_pdf_background(
    pdf_content: bytes,
    questions: List[str],
    job_id: str,
    exam_id: str,
    db
):
    """Background task to process PDF and extract question contexts"""
    try:
        logger.info(f"Starting background processing for job {job_id}")
        
        # Update status to processing
        await db.exams.update_one(
            {"_id": exam_id},
            {"$set": {"processing_status": "processing"}}
        )
        
        # Process PDF with FAISS
        questions_and_contexts = await pdf_processor_service.process_pdf_with_questions(
            pdf_content, 
            questions, 
            job_id
        )
        
        # Update exam with results
        await db.exams.update_one(
            {"_id": exam_id},
            {"$set": {
                "processing_status": "completed",
                "questions_and_contexts": questions_and_contexts
            }}
        )
        
        logger.info(f"Completed background processing for job {job_id}")
        
    except Exception as e:
        logger.error(f"Error in background processing for job {job_id}: {e}")
        # Update status to failed
        await db.exams.update_one(
            {"_id": exam_id},
            {"$set": {
                "processing_status": f"failed: {str(e)}"
            }}
        )


@router.get("/exam/{exam_id}/status")
async def get_exam_processing_status(
    exam_id: str,
    current_user: User = Depends(require_teacher),
    db=Depends(get_database)
):
    """Get the processing status of an exam"""
    exam = await db.exams.find_one({"_id": exam_id})
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    
    if exam["teacher_id"] != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return {
        "exam_id": exam_id,
        "processing_status": exam.get("processing_status", "unknown"),
        "processing_job_id": exam.get("processing_job_id"),
        "questions_and_contexts": exam.get("questions_and_contexts")
    }


@router.get("/exam/{exam_id}/contexts")
async def get_exam_contexts(
    exam_id: str,
    current_user: User = Depends(require_teacher),
    db=Depends(get_database)
):
    """Get question contexts for an exam"""
    exam = await db.exams.find_one({"_id": exam_id})
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    
    if exam["teacher_id"] != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if exam.get("processing_status") != "completed":
        raise HTTPException(
            status_code=400, 
            detail=f"Processing not completed. Status: {exam.get('processing_status')}"
        )
    
    return {
        "exam_id": exam_id,
        "questions_and_contexts": exam.get("questions_and_contexts", [])
    }


async def process_student_answer(
    db,
    exam_id: str,
    student_id: str,
    answer_file: UploadFile,
    reference_material: str,
    total_marks: int,
    teacher_id: str,
    questions_and_contexts: List[Dict[str, str]] = None
):
    """
    Process a single student answer sheet
    Performs OCR, grading, and RAG indexing
    """
    # Verify student exists
    student = await db.users.find_one({"_id": student_id, "role": "student"})
    if not student:
        raise ValueError(f"Student {student_id} not found")
    
    # Fetch exam if questions_and_contexts not provided
    if not questions_and_contexts:
        exam = await db.exams.find_one({"_id": exam_id})
        if exam:
            questions_and_contexts = exam.get("questions_and_contexts")
            if not questions_and_contexts:
                # Fallback: create structure from questions
                questions = exam.get("questions", [])
                questions_and_contexts = [
                    {
                        "question": q,
                        "context": reference_material
                    }
                    for q in questions
                ]
        else:
            # Final fallback
            questions_and_contexts = [{"question": "Answer the exam questions", "context": reference_material}]
    
    # Read file
    file_bytes = await answer_file.read()
    
    # Step 1: OCR - Extract text from handwritten image
    logger.info(f"OCR: Extracting text from handwritten answer for student {student_id}")
    ocr_text = await ocr_service.extract_text_from_file(file_bytes)
    
    # Step 2: Save file to GridFS
    file_id = await save_file_to_gridfs(
        file_bytes,
        answer_file.filename,
        metadata={
            "exam_id": exam_id,
            "student_id": student_id,
            "uploaded_by": teacher_id,
            "type": "student_answer_sheet"
        }
    )
    
    # Step 3: Grade using LLM based on textbook reference
    logger.info(f"Grading: Comparing student answer against textbook for {student_id}")
    grading_result = await llm_service.grade_submission(
        ocr_text=ocr_text,
        questions_and_contexts=questions_and_contexts,
        total_marks=total_marks
    )
    
    # Step 4: Store in ChromaDB for RAG chatbot
    logger.info(f"RAG: Indexing for chatbot - student {student_id}")
    await rag_service.ingest_exam_context(
        exam_id=exam_id,
        student_id=student_id,
        ocr_text=ocr_text,
        answer_key=reference_material,
        grading_result={
            **grading_result,
            "total_marks": total_marks
        }
    )
    
    # Step 5: Save submission to MongoDB
    submission_doc = {
        "_id": f"sub_{exam_id}_{student_id}",
        "exam_id": exam_id,
        "student_id": student_id,
        "ocr_text": ocr_text,
        "score": grading_result["score"],
        "total_marks": total_marks,
        "grade": grading_result["grade"],
        "feedback": grading_result["feedback"],
        "corrections": grading_result["corrections"],
        "file_id": file_id,
        "processed_at": datetime.utcnow()
    }
    
    # Update if exists, insert if new
    await db.submissions.update_one(
        {"_id": submission_doc["_id"]},
        {"$set": submission_doc},
        upsert=True
    )
    
    logger.info(f"Successfully processed submission for student {student_id}")


@router.get("/exams", response_model=List[Exam])
async def get_teacher_exams(
    current_user: User = Depends(require_teacher),
    db=Depends(get_database)
):
    """Get all exams created by the teacher"""
    try:
        cursor = db.exams.find({"teacher_id": current_user.id})
        exams = []
        
        async for exam_doc in cursor:
            exams.append(Exam(
                id=exam_doc["_id"],
                subject=exam_doc["subject"],
                topic=exam_doc["topic"],
                class_name=exam_doc["class_name"],
                num_questions=exam_doc.get("num_questions", 0),
                questions=exam_doc.get("questions", []),
                reference_material=exam_doc.get("reference_material", exam_doc.get("answer_key", "")),
                pdf_file_id=exam_doc.get("pdf_file_id"),
                processing_job_id=exam_doc.get("processing_job_id"),
                processing_status=exam_doc.get("processing_status", "pending"),
                questions_and_contexts=exam_doc.get("questions_and_contexts"),
                teacher_id=exam_doc["teacher_id"],
                created_at=exam_doc["created_at"]
            ))
        
        return exams
        
    except Exception as e:
        logger.error(f"Error fetching exams: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch exams"
        )


@router.get("/students", response_model=List[User])
async def get_students_by_class(
    class_name: str,
    current_user: User = Depends(require_teacher),
    db=Depends(get_database)
):
    """Get all students in a specific class"""
    try:
        cursor = db.users.find({"role": "student", "class_name": class_name})
        students = []
        
        async for student_doc in cursor:
            students.append(User(
                id=student_doc["_id"],
                email=student_doc["email"],
                full_name=student_doc["full_name"],
                role=student_doc["role"],
                class_name=student_doc.get("class_name"),
                created_at=student_doc.get("created_at", datetime.utcnow())
            ))
        
        return students
        
    except Exception as e:
        logger.error(f"Error fetching students: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch students"
        )


@router.post("/upload/{exam_id}/{student_id}", response_model=Submission)
async def upload_answer_sheet(
    exam_id: str,
    student_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(require_teacher),
    db=Depends(get_database)
):
    """
    Upload and process student's answer sheet
    Triggers: OCR -> Grading -> ChromaDB Indexing
    """
    try:
        # Verify exam exists and belongs to teacher
        exam = await db.exams.find_one({"_id": exam_id, "teacher_id": current_user.id})
        if not exam:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Exam not found"
            )
        
        # Verify student exists
        student = await db.users.find_one({"_id": student_id, "role": "student"})
        if not student:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student not found"
            )
        
        # Read file
        file_bytes = await file.read()
        
        # Step 1: OCR - Extract text
        logger.info(f"Starting OCR for exam {exam_id}, student {student_id}")
        ocr_text = await ocr_service.extract_text_from_file(file_bytes)
        
        # Step 2: Save file to GridFS
        file_id = await save_file_to_gridfs(
            file_bytes,
            file.filename,
            metadata={
                "exam_id": exam_id,
                "student_id": student_id,
                "uploaded_by": current_user.id
            }
        )
        
        # Step 3: Grade using LLM
        logger.info(f"Starting grading for exam {exam_id}, student {student_id}")
        reference_material = exam.get("reference_material", exam.get("answer_key", ""))
        # Calculate total_marks: use stored value or calculate from num_questions (10 marks per question)
        total_marks = exam.get("total_marks", exam.get("num_questions", 5) * 10)
        
        # Prepare questions_and_contexts for grading
        questions_and_contexts = exam.get("questions_and_contexts")
        if not questions_and_contexts:
            # Fallback: create structure from questions and reference material
            questions = exam.get("questions", [])
            questions_and_contexts = [
                {
                    "question": q,
                    "context": reference_material  # Use full reference material as context for each question
                }
                for q in questions
            ]
        
        grading_result = await llm_service.grade_submission(
            ocr_text=ocr_text,
            questions_and_contexts=questions_and_contexts,
            total_marks=total_marks
        )
        
        # Step 4: Store in ChromaDB for RAG
        logger.info(f"Ingesting to ChromaDB for exam {exam_id}, student {student_id}")
        await rag_service.ingest_exam_context(
            exam_id=exam_id,
            student_id=student_id,
            ocr_text=ocr_text,
            answer_key=reference_material,
            grading_result={
                **grading_result,
                "total_marks": total_marks
            }
        )
        
        # Step 5: Save submission to MongoDB
        submission_id = f"sub_{exam_id}_{student_id}"
        submission_doc = {
            "_id": submission_id,
            "exam_id": exam_id,
            "student_id": student_id,
            "ocr_text": ocr_text,
            "score": grading_result["score"],
            "total_marks": total_marks,
            "grade": grading_result["grade"],
            "feedback": grading_result["feedback"],
            "corrections": grading_result["corrections"],
            "file_id": file_id,
            "processed_at": datetime.utcnow()
        }
        
        # Update if exists, insert if new
        await db.submissions.update_one(
            {"_id": submission_doc["_id"]},
            {"$set": submission_doc},
            upsert=True
        )
        
        logger.info(f"Successfully processed submission for exam {exam_id}, student {student_id}")
        
        # Return Submission model (map _id to id for Pydantic)
        return Submission(
            id=submission_id,
            exam_id=exam_id,
            student_id=student_id,
            ocr_text=ocr_text,
            score=grading_result["score"],
            total_marks=total_marks,
            grade=grading_result["grade"],
            feedback=grading_result["feedback"],
            corrections=grading_result["corrections"],
            file_id=file_id,
            processed_at=submission_doc["processed_at"]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing answer sheet: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process answer sheet: {str(e)}"
        )
