"""
Seed script to populate database with sample data for testing
Run this after setting up the backend to quickly test the application

Usage:
    python seed_data.py
"""

import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext
from datetime import datetime

# Configuration
MONGO_URI = "mongodb://localhost:27017"
DATABASE_NAME = "smartgrade_db"

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def seed_database():
    """Seed the database with sample users and data"""
    
    client = AsyncIOMotorClient(MONGO_URI)
    db = client[DATABASE_NAME]
    
    print("🌱 Seeding SmartGrade Database...")
    print("=" * 50)
    
    # Clear existing data (optional - comment out to preserve existing data)
    # await db.users.delete_many({})
    # await db.exams.delete_many({})
    # await db.submissions.delete_many({})
    # print("✅ Cleared existing data")
    
    # Create sample users
    users = [
        {
            "_id": "teacher_demo_001",
            "email": "teacher@demo.com",
            "full_name": "Dr. Sarah Johnson",
            "role": "teacher",
            "password_hash": pwd_context.hash("password"),
            "created_at": datetime.utcnow()
        },
        {
            "_id": "student_demo_001",
            "email": "student@demo.com",
            "full_name": "Alex Smith",
            "role": "student",
            "class_name": "Class 10A",
            "password_hash": pwd_context.hash("password"),
            "created_at": datetime.utcnow()
        },
        {
            "_id": "student_demo_002",
            "email": "john@demo.com",
            "full_name": "John Davis",
            "role": "student",
            "class_name": "Class 10A",
            "password_hash": pwd_context.hash("password"),
            "created_at": datetime.utcnow()
        },
        {
            "_id": "student_demo_003",
            "email": "emma@demo.com",
            "full_name": "Emma Wilson",
            "role": "student",
            "class_name": "Class 10A",
            "password_hash": pwd_context.hash("password"),
            "created_at": datetime.utcnow()
        }
    ]
    
    for user in users:
        await db.users.update_one(
            {"_id": user["_id"]},
            {"$set": user},
            upsert=True
        )
    
    print(f"✅ Created {len(users)} sample users")
    print("\n📝 Demo Credentials:")
    print("   Teacher: teacher@demo.com / password")
    print("   Student: student@demo.com / password")
    
    # Create sample exams
    biology_answer_key = """
Question 1: Define photosynthesis and explain its importance (20 marks)
Model Answer: Photosynthesis is the biochemical process by which green plants convert light energy into chemical energy stored in glucose. It occurs in chloroplasts and requires CO2, H2O, and light. This process is crucial as it:
- Produces oxygen for respiration
- Forms the base of food chains
- Removes CO2 from atmosphere
- Stores solar energy in organic compounds

Question 2: Describe the structure and function of mitochondria (20 marks)
Model Answer: Mitochondria are double-membrane organelles known as the powerhouse of the cell. Structure includes outer membrane, inner membrane with cristae, and matrix. Functions:
- ATP production through cellular respiration
- Regulates cellular metabolism
- Involved in apoptosis
- Contains own DNA (mtDNA)

Question 3: Explain the process of cell division - Mitosis (30 marks)
Model Answer: Mitosis is cell division resulting in two identical daughter cells. Stages:
1. Prophase: Chromatin condenses, nuclear envelope breaks down
2. Metaphase: Chromosomes align at cell equator
3. Anaphase: Sister chromatids separate
4. Telophase: Nuclear envelopes reform, chromosomes decondense
Cytokinesis follows, dividing the cytoplasm

Question 4: What are enzymes and how do they work? (30 marks)
Model Answer: Enzymes are biological catalysts that speed up chemical reactions. They:
- Lower activation energy
- Have specific active sites (Lock and Key model)
- Are affected by temperature and pH
- Can be inhibited competitively or non-competitively
Examples: Amylase (starch digestion), Pepsin (protein digestion)
"""
    
    chemistry_answer_key = """
Question 1: Define isomerism with examples (15 marks)
Question 2: Explain alkane nomenclature (15 marks)
Question 3: Describe addition reactions in alkenes (25 marks)
Question 4: What are functional groups? Give 5 examples (25 marks)
"""
    
    exams = [
        {
            "_id": "exam_biology_001",
            "subject": "Biology",
            "topic": "Unit Test 1 - Cell Biology",
            "class_name": "Class 10A",
            "teacher_id": "teacher_demo_001",
            "num_questions": 4,
            "questions": [
                "Define photosynthesis and explain its importance",
                "Describe the structure and function of mitochondria",
                "Explain the process of cell division - Mitosis",
                "What are enzymes and how do they work?"
            ],
            "reference_material": biology_answer_key,
            "pdf_file_id": None,
            "processing_job_id": None,
            "processing_status": "completed",
            "questions_and_contexts": None,
            "total_marks": 100,
            "answer_key": biology_answer_key,
            "created_at": datetime.utcnow()
        },
        {
            "_id": "exam_chemistry_001",
            "subject": "Chemistry",
            "topic": "Mid-Term Exam - Organic Chemistry",
            "class_name": "Class 10A",
            "teacher_id": "teacher_demo_001",
            "num_questions": 4,
            "questions": [
                "Define isomerism with examples",
                "Explain alkane nomenclature",
                "Describe addition reactions in alkenes",
                "What are functional groups? Give 5 examples"
            ],
            "reference_material": chemistry_answer_key,
            "pdf_file_id": None,
            "processing_job_id": None,
            "processing_status": "completed",
            "questions_and_contexts": None,
            "total_marks": 80,
            "answer_key": chemistry_answer_key,
            "created_at": datetime.utcnow()
        }
    ]
    
    for exam in exams:
        await db.exams.update_one(
            {"_id": exam["_id"]},
            {"$set": exam},
            upsert=True
        )
    
    print(f"\n✅ Created {len(exams)} sample exams")
    
    print("\n" + "=" * 50)
    print("🎉 Database seeding completed successfully!")
    print("\nNext steps:")
    print("1. Start the backend server")
    print("2. Start the frontend client")
    print("3. Login with demo credentials")
    print("4. Upload answer sheets to test OCR and AI grading")
    print("\n")
    
    client.close()


if __name__ == "__main__":
    print("\n")
    asyncio.run(seed_database())
