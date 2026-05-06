import React, { useState, useEffect } from 'react';
import { teacherAPI } from '../api';
import Navbar from '../components/Navbar';

const TeacherDashboard = () => {
  const [exams, setExams] = useState([]);
  const [students, setStudents] = useState([]);
  const [showCreateExam, setShowCreateExam] = useState(false);
  const [showUpload, setShowUpload] = useState(false);
  const [showContexts, setShowContexts] = useState(false);
  const [selectedExam, setSelectedExam] = useState(null);
  const [contextsData, setContextsData] = useState(null);
  const [loadingContexts, setLoadingContexts] = useState(false);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState({ type: '', text: '' });

  const [examForm, setExamForm] = useState({
    subject: '',
    topic: '',
    class_name: '',
    num_questions: 1,
    questions: [''],
    pdf_file: null,
  });

  const [uploadForm, setUploadForm] = useState({
    student_id: '',
    file: null,
  });

  useEffect(() => {
    loadExams();
  }, []);

  const loadExams = async () => {
    try {
      const response = await teacherAPI.getExams();
      setExams(response.data);
    } catch (error) {
      console.error('Error loading exams:', error);
    }
  };

  const loadStudents = async (className) => {
    try {
      const response = await teacherAPI.getStudents(className);
      setStudents(response.data);
    } catch (error) {
      console.error('Error loading students:', error);
    }
  };

  const handleCreateExam = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMessage({ type: '', text: '' });

    try {
      if (!examForm.pdf_file) {
        setMessage({ type: 'error', text: 'Please upload PDF reference material' });
        setLoading(false);
        return;
      }

      // Validate all questions are filled
      const emptyQuestions = examForm.questions.filter(q => !q.trim());
      if (emptyQuestions.length > 0) {
        setMessage({ type: 'error', text: 'Please fill in all question fields' });
        setLoading(false);
        return;
      }

      const formData = new FormData();
      formData.append('subject', examForm.subject);
      formData.append('topic', examForm.topic);
      formData.append('class_name', examForm.class_name);
      formData.append('num_questions', examForm.num_questions);
      formData.append('questions', JSON.stringify(examForm.questions));
      formData.append('pdf_file', examForm.pdf_file);

      const response = await teacherAPI.createExam(formData);
      const newExam = response.data;
      
      setMessage({ 
        type: 'success', 
        text: `Exam created! Processing contexts in background (Job ID: ${newExam.processing_job_id})...` 
      });
      setShowCreateExam(false);
      setExamForm({
        subject: '',
        topic: '',
        class_name: '',
        num_questions: 1,
        questions: [''],
        pdf_file: null,
      });
      loadExams();
      
      // Poll for status updates
      pollExamStatus(newExam.id);
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.response?.data?.detail || 'Failed to create exam',
      });
    } finally {
      setLoading(false);
    }
  };

  const pollExamStatus = async (examId, attempts = 0) => {
    if (attempts >= 20) return; // Stop after 20 attempts (2 minutes)
    
    try {
      const response = await teacherAPI.getExamStatus(examId);
      const { processing_status } = response.data;
      
      if (processing_status === 'completed') {
        setMessage({ 
          type: 'success', 
          text: 'Exam contexts extraction completed! You can now view contexts.' 
        });
        loadExams();
      } else if (processing_status.startsWith('failed')) {
        setMessage({ 
          type: 'error', 
          text: `Context extraction failed: ${processing_status}` 
        });
        loadExams();
      } else if (processing_status === 'processing' || processing_status === 'queued') {
        // Continue polling
        setTimeout(() => pollExamStatus(examId, attempts + 1), 6000); // Poll every 6 seconds
      }
    } catch (error) {
      console.error('Error polling status:', error);
    }
  };

  const handleViewContexts = async (exam) => {
    setSelectedExam(exam);
    setLoadingContexts(true);
    setShowContexts(true);
    setContextsData(null);

    try {
      const response = await teacherAPI.getExamContexts(exam.id);
      setContextsData(response.data);
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.response?.data?.detail || 'Failed to load contexts',
      });
      setShowContexts(false);
    } finally {
      setLoadingContexts(false);
    }
  };

  const handleNumQuestionsChange = (num) => {
    const count = parseInt(num) || 1;
    const newQuestions = Array(count).fill('').map((_, i) => examForm.questions[i] || '');
    setExamForm({
      ...examForm,
      num_questions: count,
      questions: newQuestions
    });
  };

  const handleQuestionChange = (index, value) => {
    const newQuestions = [...examForm.questions];
    newQuestions[index] = value;
    setExamForm({ ...examForm, questions: newQuestions });
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!uploadForm.file || !uploadForm.student_id) {
      setMessage({ type: 'error', text: 'Please select a student and file' });
      return;
    }

    setLoading(true);
    setMessage({ type: '', text: '' });

    try {
      await teacherAPI.uploadAnswerSheet(
        selectedExam.id,
        uploadForm.student_id,
        uploadForm.file
      );
      setMessage({ type: 'success', text: 'Answer sheet processed successfully!' });
      setUploadForm({ student_id: '', file: null });
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.response?.data?.detail || 'Failed to upload answer sheet',
      });
    } finally {
      setLoading(false);
    }
  };

  const openUploadModal = (exam) => {
    setSelectedExam(exam);
    setShowUpload(true);
    loadStudents(exam.class_name);
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Teacher Dashboard</h1>
            <p className="text-gray-600 mt-1">Manage exams and student submissions</p>
          </div>
          <button
            onClick={() => setShowCreateExam(true)}
            className="btn-primary"
          >
            + Create New Exam
          </button>
        </div>

        {/* Message */}
        {message.text && (
          <div
            className={`mb-6 p-4 rounded-lg ${
              message.type === 'success'
                ? 'bg-green-100 text-green-800'
                : 'bg-red-100 text-red-800'
            }`}
          >
            {message.text}
          </div>
        )}

        {/* Exams List */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {exams.map((exam) => (
            <div key={exam.id} className="card hover:shadow-lg transition-shadow">
              <h3 className="text-xl font-semibold text-gray-900 mb-2">
                {exam.subject}
              </h3>
              <p className="text-gray-600 mb-4">{exam.topic}</p>
              <div className="space-y-2 text-sm text-gray-500 mb-4">
                <p>Class: {exam.class_name}</p>
                <p>Questions: {exam.num_questions}</p>
                <p>
                  Created: {new Date(exam.created_at).toLocaleDateString()}
                </p>
                {exam.processing_status && (
                  <div className="mt-2">
                    <p className="font-medium">Processing Status:</p>
                    <span className={`inline-block px-2 py-1 rounded text-xs ${
                      exam.processing_status === 'completed' ? 'bg-green-100 text-green-800' :
                      exam.processing_status === 'processing' ? 'bg-blue-100 text-blue-800' :
                      exam.processing_status === 'queued' ? 'bg-yellow-100 text-yellow-800' :
                      'bg-red-100 text-red-800'
                    }`}>
                      {exam.processing_status}
                    </span>
                  </div>
                )}
              </div>
              <div className="space-y-2">
                {exam.processing_status === 'completed' && (
                  <button
                    onClick={() => handleViewContexts(exam)}
                    className="w-full btn-secondary"
                  >
                    📊 View Question Contexts
                  </button>
                )}
                <button
                  onClick={() => openUploadModal(exam)}
                  className="w-full btn-primary"
                >
                  Upload Answer Sheet
                </button>
              </div>
            </div>
          ))}
        </div>

        {exams.length === 0 && (
          <div className="text-center py-12">
            <p className="text-gray-500 text-lg">No exams created yet</p>
            <button
              onClick={() => setShowCreateExam(true)}
              className="mt-4 btn-primary"
            >
              Create Your First Exam
            </button>
          </div>
        )}
      </div>

      {/* Create Exam Modal */}
      {showCreateExam && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-8 max-w-2xl w-full mx-4 max-h-[90vh] overflow-y-auto">
            <h2 className="text-2xl font-bold mb-6">Create New Exam</h2>
            <form onSubmit={handleCreateExam} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Subject
                </label>
                <input
                  type="text"
                  value={examForm.subject}
                  onChange={(e) =>
                    setExamForm({ ...examForm, subject: e.target.value })
                  }
                  required
                  className="input-field"
                  placeholder="e.g., Biology"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Topic
                </label>
                <input
                  type="text"
                  value={examForm.topic}
                  onChange={(e) =>
                    setExamForm({ ...examForm, topic: e.target.value })
                  }
                  required
                  className="input-field"
                  placeholder="e.g., Unit Test 1"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Class Name
                </label>
                <input
                  type="text"
                  value={examForm.class_name}
                  onChange={(e) =>
                    setExamForm({ ...examForm, class_name: e.target.value })
                  }
                  required
                  className="input-field"
                  placeholder="e.g., Class 10A"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Number of Questions
                </label>
                <input
                  type="number"
                  min="1"
                  max="20"
                  value={examForm.num_questions}
                  onChange={(e) => handleNumQuestionsChange(e.target.value)}
                  required
                  className="input-field"
                  placeholder="Enter number of questions"
                />
                <p className="text-xs text-gray-500 mt-1">
                  This will generate {examForm.num_questions} question field(s) below
                </p>
              </div>

              <div className="border-2 border-dashed border-indigo-300 rounded-lg p-4 bg-indigo-50">
                <label className="block text-sm font-medium text-gray-700 mb-3">
                  📝 Questions
                </label>
                <div className="space-y-3 max-h-96 overflow-y-auto">
                  {examForm.questions.map((question, index) => (
                    <div key={index}>
                      <label className="block text-xs font-medium text-gray-600 mb-1">
                        Question {index + 1}
                      </label>
                      <textarea
                        value={question}
                        onChange={(e) => handleQuestionChange(index, e.target.value)}
                        required
                        className="input-field min-h-[80px]"
                        placeholder={`Enter question ${index + 1}...`}
                      />
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  📖 Reference Material (PDF)
                </label>
                <div className="border-2 border-dashed border-green-300 rounded-lg p-4 bg-green-50">
                  <input
                    type="file"
                    accept=".pdf"
                    onChange={(e) => {
                      const file = e.target.files[0];
                      if (file) {
                        if (file.type !== 'application/pdf') {
                          setMessage({ type: 'error', text: 'Please select a PDF file' });
                          e.target.value = '';
                          return;
                        }
                        setExamForm({ ...examForm, pdf_file: file });
                        setMessage({ type: '', text: '' });
                      }
                    }}
                    required
                    className="input-field"
                  />
                  <p className="text-sm text-gray-600 mt-2">
                    <strong>Upload the reference material PDF.</strong>
                    <br />
                    This will be used to grade student answers and power the AI chatbot.
                  </p>
                  {examForm.pdf_file && (
                    <p className="text-sm text-green-700 font-medium mt-2">
                      ✓ Selected: {examForm.pdf_file.name}
                    </p>
                  )}
                </div>
              </div>

              <div className="flex space-x-4">
                <button
                  type="submit"
                  disabled={loading}
                  className="flex-1 btn-primary disabled:opacity-50"
                >
                  {loading ? 'Creating...' : 'Create Exam'}
                </button>
                <button
                  type="button"
                  onClick={() => setShowCreateExam(false)}
                  className="flex-1 btn-secondary"
                >
                  Cancel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Upload Answer Sheet Modal */}
      {showUpload && selectedExam && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-8 max-w-md w-full mx-4">
            <h2 className="text-2xl font-bold mb-6">Upload Answer Sheet</h2>
            <p className="text-gray-600 mb-4">
              Exam: {selectedExam.subject} - {selectedExam.topic}
            </p>
            <form onSubmit={handleUpload} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Select Student
                </label>
                <select
                  value={uploadForm.student_id}
                  onChange={(e) =>
                    setUploadForm({ ...uploadForm, student_id: e.target.value })
                  }
                  required
                  className="input-field"
                >
                  <option value="">Choose a student...</option>
                  {students.map((student) => (
                    <option key={student.id} value={student.id}>
                      {student.full_name} ({student.email})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Answer Sheet (PDF/Image)
                </label>
                <input
                  type="file"
                  accept="image/*,application/pdf"
                  onChange={(e) =>
                    setUploadForm({ ...uploadForm, file: e.target.files[0] })
                  }
                  required
                  className="input-field"
                />
              </div>

              <div className="flex space-x-4">
                <button
                  type="submit"
                  disabled={loading}
                  className="flex-1 btn-primary disabled:opacity-50"
                >
                  {loading ? 'Processing...' : 'Upload & Process'}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowUpload(false);
                    setUploadForm({ student_id: '', file: null });
                  }}
                  className="flex-1 btn-secondary"
                >
                  Cancel
                </button>
              </div>
            </form>
            {loading && (
              <p className="text-sm text-gray-500 mt-4 text-center">
                Processing with OCR and AI grading... This may take a minute.
              </p>
            )}
          </div>
        </div>
      )}

      {/* View Contexts Modal */}
      {showContexts && selectedExam && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg p-8 max-w-4xl w-full max-h-[90vh] overflow-y-auto">
            <div className="flex justify-between items-center mb-6">
              <div>
                <h2 className="text-2xl font-bold">Question Contexts</h2>
                <p className="text-gray-600 mt-1">
                  {selectedExam.subject} - {selectedExam.topic}
                </p>
              </div>
              <button
                onClick={() => {
                  setShowContexts(false);
                  setContextsData(null);
                }}
                className="text-gray-500 hover:text-gray-700 text-3xl"
              >
                ×
              </button>
            </div>

            {loadingContexts ? (
              <div className="text-center py-12">
                <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600"></div>
                <p className="text-gray-600 mt-4">Loading contexts...</p>
              </div>
            ) : contextsData ? (
              <div className="space-y-6">
                <div className="bg-blue-50 border-l-4 border-blue-500 p-4 mb-6">
                  <p className="text-sm text-blue-700">
                    <strong>Job ID:</strong> {contextsData.exam_id}
                  </p>
                  <p className="text-sm text-blue-700 mt-1">
                    {contextsData.questions_and_contexts?.length || 0} question(s) processed
                  </p>
                </div>

                {contextsData.questions_and_contexts?.map((item, index) => (
                  <div key={index} className="border border-gray-200 rounded-lg p-6 hover:shadow-md transition-shadow">
                    <div className="mb-4">
                      <span className="inline-block bg-indigo-100 text-indigo-800 text-xs font-semibold px-3 py-1 rounded-full">
                        Question {index + 1}
                      </span>
                      <h3 className="text-lg font-semibold text-gray-900 mt-3">
                        {item.question}
                      </h3>
                    </div>
                    
                    <div className="bg-gray-50 rounded-lg p-4">
                      <p className="text-sm font-medium text-gray-700 mb-2">
                        📚 Extracted Context from PDF:
                      </p>
                      <p className="text-sm text-gray-800 whitespace-pre-wrap leading-relaxed">
                        {item.context || 'No context found'}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-12 text-gray-500">
                No context data available
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default TeacherDashboard;
