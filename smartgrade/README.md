# SmartGrade - AI-Powered Exam Evaluation System

SmartGrade is a production-ready, full-stack application that leverages AI to automate exam grading and provide intelligent tutoring to students. It uses Google Cloud Vision for OCR, Google Gemini for evaluation, and ChromaDB for RAG-based contextual learning.

## 🚀 Features

### Teacher Module
- **Create Exams**: Set up exams with subjects, topics, and answer keys
- **Upload Answer Sheets**: Upload student answer sheets (PDF/Images)
- **Automated Processing**: OCR extraction → AI grading → RAG indexing
- **Manage Students**: View and manage students by class

### Student Module
- **View Results**: See scores, grades, and detailed feedback
- **Question Analysis**: Question-by-question breakdown with model answers
- **Performance Analytics**: Charts and insights on academic performance
- **AI Tutor Chatbot**: Context-aware chatbot powered by RAG for personalized help

## 🛠️ Technology Stack

**Backend:**
- FastAPI (Python)
- MongoDB (Motor/Pymongo) + GridFS
- ChromaDB (Vector Database)
- Google Gemini API (OCR, AI Grading & Chat)
- JWT Authentication

**Frontend:**
- React 18 (Vite)
- Tailwind CSS
- Recharts (Analytics)
- React Router
- Axios

## 📋 Prerequisites

- Python 3.9+
- Node.js 18+
- MongoDB (Local or Cloud)
- Google AI Studio Account (for Gemini API)

## ⚙️ Setup Instructions

### 1. Backend Setup

#### Navigate to server directory
```bash
cd smartgrade/server
```

#### Create Python virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

#### Install dependencies
```bash
pip install -r requirements.txt
```

#### Configure environment variables
Edit `server/.env` file with your credentials:

```env
# MongoDB
MONGO_URI=mongodb://localhost:27017
DATABASE_NAME=smartgrade_db

# Google Gemini API (handles both OCR and grading)
GEMINI_API_KEY=your_gemini_api_key_here

# JWT Secret
SECRET_KEY=your-super-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080

# ChromaDB
CHROMA_PERSIST_DIRECTORY=./chroma_db

# Server
PORT=8000
```

#### Setup Google Gemini API
1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Create an API key
3. Add to `.env` file

#### Start MongoDB
```bash
# If using local MongoDB
mongod --dbpath /path/to/data/db
```

#### Run the backend
```bash
cd app
python main.py
```

The backend will be available at `http://localhost:8000`

### 2. Frontend Setup

#### Navigate to client directory
```bash
cd smartgrade/client
```

#### Install dependencies
```bash
npm install
```

#### Start development server
```bash
npm run dev
```

The frontend will be available at `http://localhost:5173`

## 🧪 Testing the Application

### Create Test Users

1. **Register a Teacher:**
   - Go to `http://localhost:5173/login`
   - Click "Register"
   - Email: `teacher@test.com`
   - Password: `password123`
   - Role: Teacher

2. **Register a Student:**
   - Email: `student@test.com`
   - Password: `password123`
   - Role: Student

### Test Workflow

1. **Teacher Creates Exam:**
   - Login as teacher
   - Click "Create New Exam"
   - Fill in subject, topic, class name
   - Add answer key with model answers
   - Example:
     ```
     Q1. What is photosynthesis? (10 marks)
     Answer: Photosynthesis is the process by which plants convert light energy into chemical energy...
     
     Q2. Explain cell division (10 marks)
     Answer: Cell division is the process by which cells reproduce...
     ```

2. **Upload Answer Sheet:**
   - Click "Upload Answer Sheet" on an exam
   - Select a student from the list
   - Upload an image or PDF of handwritten/typed answers
   - Wait for AI processing (OCR → Grading → RAG indexing)

3. **Student Views Results:**
   - Login as the student
   - View dashboard with exam scores
   - Click on an exam to see detailed results
   - Review question-by-question feedback

4. **Chat with AI Tutor:**
   - On the exam result page, use the chatbot on the right
   - Ask questions like:
     - "Why did I lose marks in Q2?"
     - "Explain photosynthesis in simpler terms"
     - "How can I improve my score?"

## 📁 Project Structure

```
smartgrade/
├── server/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── config.py            # Configuration & settings
│   │   ├── models/
│   │   │   └── __init__.py      # Pydantic models
│   │   ├── routes/
│   │   │   ├── auth.py          # Authentication routes
│   │   │   ├── teacher.py       # Teacher routes
│   │   │   └── student.py       # Student routes
│   │   └── services/
│   │       ├── ocr_service.py   # Google Vision OCR
│   │       ├── llm_service.py   # Gemini grading & chat
│   │       ├── rag_service.py   # ChromaDB RAG
│   │       └── db_service.py    # MongoDB helpers
│   ├── .env                     # Environment variables
│   └── requirements.txt         # Python dependencies
├── client/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Login.jsx
│   │   │   ├── TeacherDashboard.jsx
│   │   │   ├── StudentDashboard.jsx
│   │   │   └── ExamResultView.jsx
│   │   ├── components/
│   │   │   ├── Navbar.jsx
│   │   │   └── ChatBot.jsx
│   │   ├── context/
│   │   │   └── AuthContext.jsx
│   │   ├── api.js               # Axios API client
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
└── README.md
```

## 🔑 API Endpoints

### Authentication
- `POST /auth/register` - Register new user
- `POST /auth/login` - Login user
- `GET /auth/me` - Get current user

### Teacher
- `POST /teacher/exam` - Create exam
- `GET /teacher/exams` - Get all exams
- `GET /teacher/students?class_name={name}` - Get students
- `POST /teacher/upload/{exam_id}/{student_id}` - Upload answer sheet

### Student
- `GET /student/exams` - Get student's exams
- `GET /student/exam/{exam_id}` - Get exam results
- `GET /student/dashboard-stats` - Get dashboard statistics
- `POST /student/chat` - Chat with AI tutor

## 🎯 Key Features Explained

### OCR Processing
- Uses Google Cloud Vision API
- Extracts text from handwritten/typed answer sheets
- Supports PDF and image formats

### AI Grading
- Google Gemini Pro analyzes answers
- Compares with model answers
- Provides marks and detailed feedback
- Generates question-by-question breakdown

### RAG System
- Stores exam context in ChromaDB
- Enables semantic search for student queries
- Chatbot provides context-aware answers
- References specific exam performance

### Authentication
- JWT-based authentication
- Role-based access control (Teacher/Student)
- Secure password hashing with bcrypt

## 🚨 Troubleshooting

### Backend Issues

**MongoDB Connection Error:**
```bash
# Check if MongoDB is running
mongosh
# Or start MongoDB service
```

**Google Vision API Error:**
- Verify service account JSON path is correct
- Ensure Vision API is enabled in GCP
- Check API quotas

**Gemini API Error:**
- Verify API key is valid
- Check API rate limits

### Frontend Issues

**CORS Errors:**
- Ensure backend is running on port 8000
- Check CORS middleware in `main.py`

**Build Errors:**
```bash
# Clear node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

## 📝 Notes

- This is a production-ready template. Add additional security measures for production deployment.
- Store sensitive credentials in environment variables or secret managers.
- Monitor API usage to stay within quota limits.
- Consider implementing rate limiting for API endpoints.

## 🎓 Use Cases

- **Educational Institutions**: Automate grading for large classes
- **Online Learning Platforms**: Provide instant feedback
- **Tutoring Services**: Offer AI-powered personalized help
- **Assessment Centers**: Streamline evaluation processes

## 📄 License

MIT License - feel free to use this project for educational or commercial purposes.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

---

**Built with ❤️ using FastAPI, React, Google AI, and ChromaDB**
