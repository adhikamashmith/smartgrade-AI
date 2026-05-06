from fastapi import APIRouter, HTTPException, status, Depends
from typing import List
import logging
import re

from app.models import Exam, Submission, User, UserRole, ChatRequest, ChatResponse
from app.routes.auth import get_current_user
from app.services.db_service import get_database
from app.services.llm_service import llm_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/student", tags=["Student"])


def require_student(current_user: User = Depends(get_current_user)) -> User:
    """Dependency to ensure user is a student"""
    if current_user.role != UserRole.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can access this endpoint"
        )
    return current_user


@router.get("/exams", response_model=List[dict])
async def get_student_exams(
    current_user: User = Depends(require_student),
    db=Depends(get_database)
):
    """
    Get all exams for the student's class
    Returns exam info along with submission status
    """
    try:
        # Get all exams for student's class
        exam_cursor = db.exams.find({"class_name": current_user.class_name})
        exams_data = []
        
        async for exam_doc in exam_cursor:
            # Check if student has a submission for this exam
            submission = await db.submissions.find_one({
                "exam_id": exam_doc["_id"],
                "student_id": current_user.id
            })
            
            exam_data = {
                "id": exam_doc["_id"],
                "subject": exam_doc["subject"],
                "topic": exam_doc["topic"],
                "class_name": exam_doc["class_name"],
                "total_marks": exam_doc.get("total_marks", exam_doc.get("num_questions", 5) * 10),
                "created_at": exam_doc["created_at"],
                "has_submission": submission is not None,
                "status": submission.get("score") is not None if submission else False,
                "score": submission.get("score") if submission else None,
                "grade": submission.get("grade") if submission else None
            }
            
            exams_data.append(exam_data)
        
        return exams_data
        
    except Exception as e:
        logger.error(f"Error fetching student exams: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch exams"
        )


@router.get("/exam/{exam_id}", response_model=Submission)
async def get_exam_results(
    exam_id: str,
    current_user: User = Depends(require_student),
    db=Depends(get_database)
):
    """
    Get detailed results for a specific exam
    Shows score, grade, question-by-question breakdown, and AI feedback
    """
    try:
        # Get submission
        submission = await db.submissions.find_one({
            "exam_id": exam_id,
            "student_id": current_user.id
        })
        
        if not submission:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No submission found for this exam"
            )
        
        # Convert _id to id for Pydantic model
        submission["id"] = submission.pop("_id")
        return Submission(**submission)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching exam results: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch exam results"
        )


@router.post("/chat", response_model=ChatResponse)
async def chat_with_tutor(
    chat_request: ChatRequest,
    current_user: User = Depends(require_student),
    db=Depends(get_database)
):
    """
    Context-only chatbot powered by Gemini.
    Answers only questions relevant to the student's selected exam result.
    """
    try:
        submission = await db.submissions.find_one({
            "exam_id": chat_request.exam_id,
            "student_id": current_user.id
        })

        if not submission:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No submission found for this exam"
            )

        exam = await db.exams.find_one({"_id": chat_request.exam_id})

        subject = exam.get("subject", "") if exam else ""
        topic = exam.get("topic", "") if exam else ""
        overall_feedback = submission.get("feedback", "")
        corrections = submission.get("corrections", [])

        context_parts = [f"Subject: {subject}", f"Topic: {topic}", f"Overall feedback: {overall_feedback}"]
        for correction in corrections[:8]:
            context_parts.append(
                " | ".join([
                    f"Q{correction.get('question_number', '')}: {correction.get('question', '')}",
                    f"Marks: {correction.get('marks_obtained', 0)}/{correction.get('max_marks', 0)}",
                    f"Expected: {correction.get('model_answer', '')}",
                    f"Feedback: {correction.get('feedback', '')}",
                ])
            )

        context_summary = "\n".join(context_parts)
        context_summary = context_summary[:3500]

        # Lightweight relevance gate (no model call for out-of-context queries)
        def tokenize(text: str):
            return set(re.findall(r"[a-zA-Z]{3,}", (text or "").lower()))

        question_tokens = tokenize(chat_request.question)
        context_tokens = tokenize(context_summary)
        overlap = question_tokens.intersection(context_tokens)

        exam_keywords = {
            "exam", "question", "answer", "marks", "score", "grade", "feedback",
            "mistake", "mistakes", "improve", "correction", "topic", "subject"
        }

        is_relevant = len(overlap) >= 2 or len(question_tokens.intersection(exam_keywords)) >= 1

        if not is_relevant:
            return ChatResponse(
                answer="I can only answer questions related to this exam result (marks, mistakes, feedback, model answers, and improvements).",
                sources=[]
            )

        logger.info(f"Generating context-only chat response for student {current_user.id}")
        answer = await llm_service.chat_with_tutor(
            question=chat_request.question,
            context_summary=context_summary,
        )
        
        return ChatResponse(
            answer=answer,
            sources=[]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in chat: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate response: {str(e)}"
        )


@router.get("/dashboard-stats")
async def get_dashboard_stats(
    current_user: User = Depends(require_student),
    db=Depends(get_database)
):
    """Get student dashboard statistics"""
    try:
        # Count total exams for the class
        total_exams = await db.exams.count_documents({"class_name": current_user.class_name})
        
        # Get all submissions for this student
        submission_cursor = db.submissions.find({"student_id": current_user.id})
        submissions = []
        total_score = 0
        total_marks = 0
        
        async for sub in submission_cursor:
            submissions.append(sub)
            total_score += sub["score"]
            total_marks += sub["total_marks"]
        
        completed_exams = len(submissions)
        average_percentage = (total_score / total_marks * 100) if total_marks > 0 else 0
        
        # Get grade distribution
        grade_counts = {}
        for sub in submissions:
            grade = sub["grade"]
            grade_counts[grade] = grade_counts.get(grade, 0) + 1
        
        return {
            "total_exams": total_exams,
            "completed_exams": completed_exams,
            "pending_exams": total_exams - completed_exams,
            "average_percentage": round(average_percentage, 2),
            "grade_distribution": grade_counts,
            "total_score": total_score,
            "total_marks": total_marks
        }
        
    except Exception as e:
        logger.error(f"Error fetching dashboard stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch dashboard statistics"
        )
