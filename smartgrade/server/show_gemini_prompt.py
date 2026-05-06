import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import json

async def show_prompt_data():
    client = AsyncIOMotorClient('mongodb://localhost:27017')
    db = client['smartgrade_db']
    
    # Get an exam
    exam = await db.exams.find_one({'_id': 'exam_biology_001'})
    
    if not exam:
        print("No exam found")
        return
    
    print("=" * 80)
    print("DATA SENT TO GEMINI API FOR GRADING")
    print("=" * 80)
    
    print("\n📋 EXAM INFO:")
    print(f"  Total Marks: {exam.get('total_marks')}")
    print(f"  Number of Questions: {len(exam.get('questions', []))}")
    
    print("\n📝 MOCK OCR TEXT (Student's Answers):")
    print("-" * 80)
    with open('mock_ocr_text.txt', 'r') as f:
        ocr_text = f.read()
        print(ocr_text)
    
    print("\n" + "=" * 80)
    print("📚 QUESTIONS AND CONTEXTS (from exam):")
    print("=" * 80)
    
    questions_and_contexts = exam.get('questions_and_contexts')
    
    if questions_and_contexts:
        for idx, qc in enumerate(questions_and_contexts, 1):
            print(f"\n**Question {idx}:** {qc['question']}")
            print(f"**Reference Context:** {qc['context'][:200]}...")  # First 200 chars
            print("-" * 80)
    else:
        print("NOT PROCESSED YET - Would use full reference material as fallback")
        print("\nFallback Questions:")
        for idx, q in enumerate(exam.get('questions', []), 1):
            print(f"  {idx}. {q}")
    
    print("\n" + "=" * 80)
    print("🤖 ACTUAL PROMPT SENT TO GEMINI:")
    print("=" * 80)
    
    # Reconstruct the prompt
    questions_text = ""
    if questions_and_contexts:
        for idx, qc in enumerate(questions_and_contexts, 1):
            questions_text += f"\n\n**Question {idx}:** {qc['question']}\n"
            questions_text += f"**Reference Context:** {qc['context']}\n"
    else:
        # Fallback
        questions = exam.get('questions', [])
        reference_material = exam.get('reference_material', '')
        for idx, question in enumerate(questions, 1):
            questions_text += f"\n\n**Question {idx}:** {question}\n"
            questions_text += f"**Reference Context:** {reference_material[:500]}...\n"
    
    prompt = f"""You are an expert exam evaluator. Analyze the student's answer sheet and provide detailed grading.

**Questions and Reference Material:**{questions_text}

**Student's Answers (OCR extracted):**
{ocr_text}

**Total Marks:** {exam.get('total_marks')}
**Number of Questions:** {len(exam.get('questions', []))}

Provide your evaluation in the following JSON format:
{{
    "score": <total marks obtained>,
    "feedback": "<overall feedback on strengths and weaknesses>",
    "corrections": [
        {{
            "question_number": <number>,
            "student_answer": "<what student wrote>",
            "model_answer": "<expected answer based on reference context>",
            "marks_obtained": <marks>,
            "max_marks": <max marks for this question>,
            "feedback": "<specific feedback for this question>"
        }}
    ]
}}

Evaluate each answer based on:
1. Accuracy compared to the reference context
2. Completeness of the answer
3. Understanding of the concept

Be fair, constructive, and educational in your feedback. Identify specific areas of improvement."""
    
    print(prompt)
    print("\n" + "=" * 80)
    print(f"📊 PROMPT LENGTH: {len(prompt)} characters")
    print("=" * 80)

asyncio.run(show_prompt_data())
