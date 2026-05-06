import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { studentAPI } from '../api';
import Navbar from '../components/Navbar';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

const StudentDashboard = () => {
  const [exams, setExams] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [examsResponse, statsResponse] = await Promise.all([
        studentAPI.getExams(),
        studentAPI.getDashboardStats(),
      ]);
      setExams(examsResponse.data);
      setStats(statsResponse.data);
    } catch (error) {
      console.error('Error loading data:', error);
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

  const gradeChartData = stats?.grade_distribution
    ? Object.entries(stats.grade_distribution).map(([grade, count]) => ({
        grade,
        count,
      }))
    : [];

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="flex items-center justify-center h-96">
          <p className="text-gray-500">Loading...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <h1 className="text-3xl font-bold text-gray-900 mb-8">Student Dashboard</h1>

        {/* Stats Cards */}
        {stats && (
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
            <div className="card">
              <p className="text-sm text-gray-600 mb-1">Total Exams</p>
              <p className="text-3xl font-bold text-primary-600">{stats.total_exams}</p>
            </div>
            <div className="card">
              <p className="text-sm text-gray-600 mb-1">Completed</p>
              <p className="text-3xl font-bold text-green-600">{stats.completed_exams}</p>
            </div>
            <div className="card">
              <p className="text-sm text-gray-600 mb-1">Pending</p>
              <p className="text-3xl font-bold text-orange-600">{stats.pending_exams}</p>
            </div>
            <div className="card">
              <p className="text-sm text-gray-600 mb-1">Average Score</p>
              <p className="text-3xl font-bold text-blue-600">
                {stats.average_percentage.toFixed(1)}%
              </p>
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Exams List */}
          <div className="lg:col-span-2">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">My Exams</h2>
            <div className="space-y-4">
              {exams.map((exam) => (
                <div
                  key={exam.id}
                  className="card hover:shadow-lg transition-shadow cursor-pointer"
                  onClick={() =>
                    exam.has_submission && exam.status && navigate(`/student/exam/${exam.id}`)
                  }
                >
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <h3 className="text-xl font-semibold text-gray-900 mb-1">
                        {exam.subject}
                      </h3>
                      <p className="text-gray-600 mb-3">{exam.topic}</p>
                      <div className="flex items-center space-x-4 text-sm text-gray-500">
                        <span>Total Marks: {exam.total_marks}</span>
                        <span>
                          Date: {new Date(exam.created_at).toLocaleDateString()}
                        </span>
                      </div>
                    </div>
                    <div className="text-right">
                      {exam.has_submission ? (
                        exam.status ? (
                          <>
                            <div className="mb-2">
                              <span className="inline-block px-3 py-1 bg-green-100 text-green-800 rounded-full text-xs font-medium">
                                ✓ Evaluated
                              </span>
                            </div>
                            <div
                              className={`inline-block px-3 py-1 rounded-full font-semibold text-sm mb-2 ${getGradeColor(
                                exam.grade
                              )}`}
                            >
                              {exam.grade}
                            </div>
                            <p className="text-2xl font-bold text-gray-900">
                              {exam.score}/{exam.total_marks}
                            </p>
                          </>
                        ) : (
                          <span className="inline-block px-3 py-1 bg-yellow-100 text-yellow-800 rounded-full text-sm font-medium">
                            Pending Evaluation
                          </span>
                        )
                      ) : (
                        <span className="inline-block px-3 py-1 bg-gray-100 text-gray-800 rounded-full text-sm font-medium">
                          Not Submitted
                        </span>
                      )}
                    </div>
                  </div>
                  {exam.has_submission && exam.status && (
                    <div className="mt-4 pt-4 border-t border-gray-200">
                      <button className="text-primary-600 hover:text-primary-700 font-medium text-sm">
                        View Details & Chat with AI Tutor →
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>

            {exams.length === 0 && (
              <div className="card text-center py-12">
                <p className="text-gray-500 text-lg">No exams available yet</p>
              </div>
            )}
          </div>

          {/* Analytics Sidebar */}
          <div>
            <h2 className="text-2xl font-bold text-gray-900 mb-4">Performance Analytics</h2>
            
            {gradeChartData.length > 0 ? (
              <div className="card">
                <h3 className="text-lg font-semibold mb-4">Grade Distribution</h3>
                <ResponsiveContainer width="100%" height={250}>
                  <BarChart data={gradeChartData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="grade" />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="count" fill="#0ea5e9" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="card">
                <p className="text-gray-500 text-center py-8">
                  Complete exams to see analytics
                </p>
              </div>
            )}

            {stats && stats.completed_exams > 0 && (
              <div className="card mt-6">
                <h3 className="text-lg font-semibold mb-4">Overall Performance</h3>
                <div className="space-y-3">
                  <div className="flex justify-between">
                    <span className="text-gray-600">Total Score</span>
                    <span className="font-semibold">
                      {stats.total_score}/{stats.total_marks}
                    </span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div
                      className="bg-primary-600 h-2 rounded-full"
                      style={{
                        width: `${stats.average_percentage}%`,
                      }}
                    ></div>
                  </div>
                  <p className="text-sm text-gray-600 text-center">
                    {stats.average_percentage >= 80
                      ? 'Excellent performance! Keep it up! 🎉'
                      : stats.average_percentage >= 60
                      ? 'Good work! Room for improvement 📚'
                      : 'Focus on weak areas for better results 💪'}
                  </p>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default StudentDashboard;
