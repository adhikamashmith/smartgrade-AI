# SmartGrade - Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Prerequisites Checklist
- ✅ Python 3.9+ installed
- ✅ Node.js 18+ installed
- ✅ MongoDB running (local or cloud)
- ✅ Google Gemini API key

### Step 1: Install Dependencies (One-time setup)

**Windows:**
```bash
# Run the installation script
install.bat
```

**Manual Installation:**
```bash
# Backend
cd server
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt

# Frontend
cd ../client
npm install
```

### Step 2: Configure Environment Variables

Edit `server/.env`:

```env
MONGO_URI=mongodb://localhost:27017
DATABASE_NAME=smartgrade_db
GEMINI_API_KEY=your_api_key_here
SECRET_KEY=your-secret-key
```

### Step 3: Get API Credentials

**Google Gemini:**
1. Visit: https://makersuite.google.com/app/apikey
2. Create API key → Copy to .env

### Step 4: Start the Application

**Terminal 1 - Backend:**
```bash
start-backend.bat
# Or manually: cd server/app && python main.py
```

**Terminal 2 - Frontend:**
```bash
start-frontend.bat
# Or manually: cd client && npm run dev
```

**Terminal 3 - MongoDB (if local):**
```bash
mongod --dbpath /path/to/data/db
```

### Step 5: Access the Application

1. Open browser: `http://localhost:5173`
2. Register as Teacher or Student
3. Start creating/taking exams!

## 🎯 First Test Run

### As Teacher:
1. **Register:** teacher@test.com / password123
2. **Create Exam:**
   - Subject: Biology
   - Topic: Unit Test 1
   - Class: 10A
   - Answer Key: Add model answers
3. **Upload Answer Sheet:**
   - Select exam → Choose student → Upload PDF/Image
   - Wait for AI processing (~30-60 seconds)

### As Student:
1. **Register:** student@test.com / password123
2. **View Dashboard:** See exams and scores
3. **View Results:** Click exam → See detailed feedback
4. **Chat with AI:** Ask questions about your performance

## ⚡ Common Issues & Solutions

### "MongoDB Connection Failed"
```bash
# Start MongoDB
mongod --dbpath C:\data\db
```

### "Google Vision API Error"
- Verify Gemini API key is correct in .env
- Check API rate limits

### "CORS Error"
- Ensure backend is on port 8000
- Check frontend is on port 5173

### "Module Not Found"
```bash
# Backend
cd server
pip install -r requirements.txt

# Frontend
cd client
npm install
```

## 📊 Sample Answer Key Format

```text
Question 1: Define photosynthesis (10 marks)
Model Answer: Photosynthesis is the biochemical process by which green plants, 
algae, and some bacteria convert light energy (usually from the sun) into 
chemical energy stored in glucose molecules. This process occurs primarily in 
the chloroplasts and requires carbon dioxide, water, and light.

Key Points (2 marks each):
- Light energy conversion
- Requires chlorophyll
- Produces glucose and oxygen
- Uses CO2 and H2O
- Occurs in chloroplasts

Question 2: Explain the water cycle (15 marks)
Model Answer: The water cycle is the continuous movement of water on, above, 
and below Earth's surface...
```

## 🎓 Tips for Best Results

### For OCR:
- ✅ Use clear, high-resolution images
- ✅ Ensure good lighting
- ✅ Avoid handwriting that's too small
- ✅ PDF works best for typed content

### For AI Grading:
- ✅ Provide detailed answer keys
- ✅ Include marking schemes
- ✅ Specify point allocations
- ✅ Use clear question numbering

### For RAG Chatbot:
- ✅ Ask specific questions
- ✅ Reference question numbers
- ✅ Request explanations or clarifications
- ✅ Ask for improvement suggestions

## 📞 Need Help?

1. Check README.md for detailed documentation
2. Review API endpoint documentation at http://localhost:8000/docs
3. Examine browser console for frontend errors
4. Check backend logs for server errors

## 🎉 You're All Set!

Your SmartGrade application is now ready. Start automating exam grading and 
providing AI-powered learning assistance to students!

Happy grading! 📚✨
