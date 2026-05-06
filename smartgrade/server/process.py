from flask import Flask, request, jsonify
from flask_cors import CORS
from threading import Thread
import uuid
import os
from pymongo import MongoClient

from PyPDF2 import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
# from langchain.prompts import ChatPromptTemplate
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.vectorstores import FAISS
from google import genai
from app.services.gemini_embeddings import GeminiEmbeddings

GOOGLE_API_KEY = ""

client = genai.Client(api_key=GOOGLE_API_KEY)
embeddings_model = GeminiEmbeddings(api_key=GOOGLE_API_KEY)

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# MongoDB Configuration
mongo_client = MongoClient("mongodb://localhost:27017/")
db = mongo_client["smartgrade_db"]
questions_collection = db["questions_contexts"]

# In-memory job store (fine for small project)
jobs = {}


# ----------------------------
# Your Existing Logic (unchanged)
# ----------------------------

def get_pdf_text(pdf_path):
    text = ""
    pdf_reader = PdfReader(pdf_path)
    for page in pdf_reader.pages:
        text += page.extract_text() or ""
    return text


def get_text_chunks(text):
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=100   # better retrieval
    )
    return text_splitter.split_text(text)


def get_vector_store(text_chunks, job_id):
    vector_store = FAISS.from_texts(text_chunks, embedding=embeddings_model)

    # Save separate index per job
    save_path = f"faiss_index_{job_id}"
    vector_store.save_local(save_path)

def llm(question, context):
    prompt_template = ChatPromptTemplate.from_template("Answer the question based only on the following context: {context} --- Answer the question based on the above context: {question}")
    prompt = prompt_template.format(context=context, question=question)
    response = client.models.generate_content(
        model="gemini-2.5-flash-lite",
        contents=prompt,
    )

    
    return response.text

def get_context(question,job_id):
    new_db = FAISS.load_local(f"faiss_index_{job_id}", embeddings_model, allow_dangerous_deserialization=True)
    docs = new_db.similarity_search(question , k=2)
    context = "\n".join([doc.page_content for doc in docs])
    return context

def get_embeddings(questions):
    for question in questions:
        new_db = FAISS.load_local("faiss_index", embeddings_model, allow_dangerous_deserialization=True)
        docs = new_db.similarity_search(question)
        context = "\n".join([doc.page_content for doc in docs])
    
   
# ----------------------------
# Background Worker Function
# ----------------------------

def process_pdf_and_questions(pdf_path, job_id, questions):
    try:
        jobs[job_id] = "processing"

        # Process PDF and create embeddings
        extracted_text = get_pdf_text(pdf_path)
        text_chunks = get_text_chunks(extracted_text)
        get_vector_store(text_chunks, job_id)

        # Get context for each question
        questions_and_contexts = []
        for question in questions:
            context = get_context(question, job_id)
            questions_and_contexts.append({
                "question": question,
                "context": context
            })

        # Save to MongoDB
        document = {
            "job_id": job_id,
            "questions_and_contexts": questions_and_contexts
        }
        questions_collection.insert_one(document)

        jobs[job_id] = "completed"

    except Exception as e:
        jobs[job_id] = f"failed: {str(e)}"


# ----------------------------
# Flask Endpoints
# ----------------------------

@app.route("/upload", methods=["POST"])
def upload_pdf():
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files['file']
    
    # Get questions from request (can be JSON or form data)
    questions = request.form.get('questions')
    if questions:
        import json
        try:
            questions = json.loads(questions)
        except:
            return jsonify({"error": "Invalid questions format. Must be JSON array"}), 400
    else:
        return jsonify({"error": "No questions provided"}), 400
    
    # Auto-generate job_id
    job_id = str(uuid.uuid4())
    jobs[job_id] = "queued"

    save_path = f"uploads/{job_id}.pdf"
    os.makedirs("uploads", exist_ok=True)
    file.save(save_path)

    # Start background thread with questions
    thread = Thread(target=process_pdf_and_questions, args=(save_path, job_id, questions))
    thread.start()

    return jsonify({
        "message": "Processing started",
        "job_id": job_id
    }), 202


@app.route("/status/<job_id>", methods=["GET"])
def check_status(job_id):
    status = jobs.get(job_id, "not_found")
    return jsonify({
        "job_id": job_id,
        "status": status
    })


@app.route("/questions/<job_id>", methods=["GET"])
def get_questions_contexts(job_id):
    """Retrieve questions and contexts for a given job_id from MongoDB"""
    try:
        document = questions_collection.find_one({"job_id": job_id}, {"_id": 0})
        if document:
            return jsonify(document), 200
        else:
            return jsonify({"error": "Job ID not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)