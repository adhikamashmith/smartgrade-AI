import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { studentAPI } from '../api';
import Navbar from '../components/Navbar';
import ChatBot from '../components/ChatBot';

const ExamResultView = () => {
  const { examId } = useParams();
  const navigate = useNavigate();
  const [submission, setSubmission] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadExamResults();
  }, [examId]);

  const loadExamResults = async () => {
    try {
      const response = await studentAPI.getExamResults(examId);
      setSubmission(response.data);
    } catch (error) {
      console.error('Error loading exam results:', error);
      if (error.response?.status === 404) {
        navigate('/student/dashboard');
      }
    } finally {
      setLoading(false);
    }
  };

  const getGradeColor = (grade) => {
    const colors = {
      'A+': 'text-green-600 bg-green-100',
      'A': 'text-green-600 bg-green-100',
      'B': 'text-blue-600 bg-blue-100',
      'C': 'text-yellow-600 bg-yellow-100',
      'D': 'text-orange-600 bg-orange-100',
      'F': 'text-red-600 bg-red-100',
    };
    return colors[grade] || 'text-gray-600 bg-gray-100';
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="flex items-center justify-center h-96">
          <p className="text-gray-500">Loading results...</p>
        </div>
      </div>
    );
  }

  if (!submission) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="flex items-center justify-center h-96">
          <p className="text-gray-500">No results found</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Back Button */}
        <button
          onClick={() => navigate('/student/dashboard')}
          className="mb-4 text-primary-600 hover:text-primary-700 font-medium"
        >
          ← Back to Dashboard
        </button>

        {/* Header with Score */}
        <div className="mb-8 card">
          <div className="flex justify-between items-center">
            <div>
              <h1 className="text-3xl font-bold text-gray-900 mb-2">Exam Results</h1>
              <p className="text-gray-600">
                Processed on: {new Date(submission.processed_at).toLocaleString()}
              </p>
            </div>
            <div className="text-right">
              <div
                className={`inline-block px-4 py-2 rounded-lg font-bold text-2xl mb-2 ${getGradeColor(
                  submission.grade
                )}`}
              >
                {submission.grade}
              </div>
              <p className="text-3xl font-bold text-gray-900">
                {submission.score}/{submission.total_marks}
              </p>
              <p className="text-sm text-gray-600">
                {((submission.score / submission.total_marks) * 100).toFixed(1)}%
              </p>
            </div>
          </div>
        </div>

        {/* Split View: Results & Chatbot */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Left: Results & Analysis */}
          <div className="space-y-6">
            {/* Overall Feedback */}
            <div className="card">
              <h2 className="text-xl font-bold text-gray-900 mb-4">Overall Feedback</h2>
              <div className="bg-blue-50 border-l-4 border-blue-500 p-4 rounded">
                <p className="text-gray-700 whitespace-pre-wrap">{submission.feedback}</p>
              </div>
            </div>

            {/* Question-by-Question Breakdown */}
            <div className="card">
              <h2 className="text-xl font-bold text-gray-900 mb-4">
                Question-by-Question Analysis
              </h2>
              <div className="space-y-4">
                {submission.corrections && submission.corrections.length > 0 ? (
                  submission.corrections.map((correction, index) => (
                    <div
                      key={index}
                      className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow"
                    >
                      <div className="flex justify-between items-start mb-3">
                        <h3 className="font-semibold text-lg text-gray-900">
                          Question {correction.question_number}
                        </h3>
                        <span
                          className={`px-3 py-1 rounded-full text-sm font-medium ${
                            correction.marks_obtained === correction.max_marks
                              ? 'bg-green-100 text-green-800'
                              : correction.marks_obtained > correction.max_marks / 2
                              ? 'bg-yellow-100 text-yellow-800'
                              : 'bg-red-100 text-red-800'
                          }`}
                        >
                          {correction.marks_obtained}/{correction.max_marks}
                        </span>
                      </div>

                      <div className="space-y-3 text-sm">
                        {correction.question && (
                          <div>
                            <p className="font-medium text-gray-700 mb-1">Question:</p>
                            <p className="text-gray-800 bg-purple-50 p-2 rounded border-l-4 border-purple-500">
                              {correction.question}
                            </p>
                          </div>
                        )}
                        
                        <div>
                          <p className="font-medium text-gray-700 mb-1">Your Answer:</p>
                          <p className="text-gray-600 bg-gray-50 p-2 rounded">
                            {correction.student_answer}
                          </p>
                        </div>

                        <div>
                          <p className="font-medium text-gray-700 mb-1">Model Answer:</p>
                          <p className="text-gray-600 bg-green-50 p-2 rounded">
                            {correction.model_answer}
                          </p>
                        </div>

                        <div>
                          <p className="font-medium text-gray-700 mb-1">Feedback:</p>
                          <p className="text-gray-600 bg-blue-50 p-2 rounded">
                            {correction.feedback}
                          </p>
                        </div>
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="text-gray-500 text-center py-4">
                    No detailed breakdown available
                  </p>
                )}
              </div>
            </div>

            {/* Performance Insights */}
            <div className="card">
              <h2 className="text-xl font-bold text-gray-900 mb-4">Performance Insights</h2>
              <div className="space-y-3">
                {submission.corrections && submission.corrections.length > 0 && (
                  <>
                    <div className="flex justify-between items-center p-3 bg-green-50 rounded-lg">
                      <span className="text-gray-700">Correct Answers</span>
                      <span className="font-bold text-green-600">
                        {
                          submission.corrections.filter(
                            (c) => c.marks_obtained === c.max_marks
                          ).length
                        }
                        /{submission.corrections.length}
                      </span>
                    </div>
                    <div className="flex justify-between items-center p-3 bg-yellow-50 rounded-lg">
                      <span className="text-gray-700">Partial Credit</span>
                      <span className="font-bold text-yellow-600">
                        {
                          submission.corrections.filter(
                            (c) =>
                              c.marks_obtained > 0 &&
                              c.marks_obtained < c.max_marks
                          ).length
                        }
                        /{submission.corrections.length}
                      </span>
                    </div>
                    <div className="flex justify-between items-center p-3 bg-red-50 rounded-lg">
                      <span className="text-gray-700">Incorrect</span>
                      <span className="font-bold text-red-600">
                        {
                          submission.corrections.filter(
                            (c) => c.marks_obtained === 0
                          ).length
                        }
                        /{submission.corrections.length}
                      </span>
                    </div>
                  </>
                )}
              </div>
            </div>
          </div>

          {/* Right: AI Chatbot */}
          <div className="lg:sticky lg:top-8 h-[calc(100vh-12rem)]">
            <ChatBot examId={examId} />
          </div>
        </div>
      </div>
    </div>
  );
};

export default ExamResultView;
