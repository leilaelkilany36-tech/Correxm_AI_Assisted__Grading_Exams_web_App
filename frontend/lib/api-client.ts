/**
 * Reusable Axios API Client
 *
 * Configured axios instance for making requests to the Flask backend
 */

import axios from "axios";
import { authClient } from "./auth-client";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:5000";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 10000,
});

apiClient.interceptors.request.use(
  async (config) => {
    try {
      const { data, error } = await authClient.token();

      if (data?.token) {
        config.headers.Authorization = `Bearer ${data.token}`;
      }
    } catch (error) {
      console.warn("Failed to retrieve JWT token:", error);
    }

    return config;
  },
  (error) => {
    return Promise.reject(error);
  },
);

apiClient.interceptors.response.use(
  (response) => {
    return response;
  },
  (error) => {
    if (error.response) {
      console.error(
        `API Error: status=${error.response.status ?? "unknown"} url=${error.config?.url ?? "unknown"} data=${JSON.stringify(error.response.data)} message=${error.message}`,
      );
    } else if (error.request) {
      console.error(
        `No response from server: method=${error.config?.method ?? "unknown"} url=${error.config?.url ?? "unknown"} code=${error.code ?? "unknown"} message=${error.message}`,
      );
    } else {
      console.error("Error:", error.message);
    }
    return Promise.reject(error);
  },
);

export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
  count?: number;
}

export interface User {
  id: string;
  name: string;
  email: string;
  emailVerified: boolean;
  image?: string;
  role: "student" | "teacher" | "admin";
  createdAt: string;
  updatedAt: string;
  taughtClassesCount?: number;
  enrollmentsCount?: number;
}

// Classroom types
export interface Classroom {
  id: string;
  name: string;
  description?: string;
  major?: "IL" | "SDBDIA" | "SITCN" | "MGSI";
  academicYear: string;
  instructorId: string;
  instructor?: User;
  studentsCount?: number;
  examsCount?: number;
  createdAt: string;
  updatedAt: string;
}

export interface ClassroomStudent extends User {
  enrolledAt: string;
  examNumber: number;
  submissionsCount: number;
  averageScore: number;
}

export interface ExamOption {
  id: string;
  text: string;
  isCorrect?: boolean;
}

export interface SubQuestion {
  id: string;
  parentQuestionId: string;
  questionNumber: string;
  text: string;
  points?: number;
  type?: "mcq" | "open" | "algorithm" | "proof" | "calculation";
  createdAt: string;
  updatedAt: string;
}

export interface Question {
  id: string;
  sectionId: string;
  questionNumber: string;
  text: string;
  points?: number;
  type: "mcq" | "open" | "algorithm" | "proof" | "calculation";
  options?: ExamOption[];
  order: number;
  createdAt: string;
  updatedAt: string;
  subQuestions?: SubQuestion[];
}

export interface Section {
  id: string;
  examId: string;
  title: string;
  type: "qcm" | "written" | "mixed";
  points?: number;
  order: number;
  createdAt: string;
  updatedAt: string;
  questions?: Question[];
}

export interface Exam {
  id: string;
  title: string;
  type: "qcm" | "written";
  classroomId: string;
  totalScore: number;
  pdfUrl?: string;
  examTranscript?: string;
  gradingCriteria?: string;
  createdAt: string;
  updatedAt: string;
  questionsCount?: number;
  submissionsCount?: number;
  sectionsCount?: number;
  sections?: Section[];
  orphanQuestions?: Question[];
}

export interface SubmissionQuestion {
  id: string;
  sectionId: string;
  parentQuestionId?: string;
  questionNumber: string;
  order: number;
  questionText?: string;
  questionType: "mcq" | "open" | "algorithm" | "proof" | "calculation" | "truefalse" | "shortanswer";
  options?: ExamOption[];
  studentAnswer?: string;
  isAnswered: boolean;
  score?: number;
  feedback?: string;
  isCorrect?: boolean;
  examQuestionId?: string;
  maxPoints?: number;
  subQuestions?: SubmissionQuestion[];
  createdAt: string;
  updatedAt: string;
}

export interface SubmissionSection {
  id: string;
  submissionId: string;
  title: string;
  type: "qcm" | "written" | "mixed";
  order: number;
  questions?: SubmissionQuestion[];
  createdAt: string;
  updatedAt: string;
}

export interface Submission {
  id: string;
  examId: string;
  studentId: string;
  studentName: string;
  studentEmail: string;
  fileUrl: string;
  pageCount: number;
  submissionTranscript?: string;
  status:
    | "PENDING_PROCESSING"
    | "PROCESSING"
    | "TRANSCRIPTION_A_VERIFIER"
    | "NEEDS_MANUAL_REVIEW"
    | "FAILED"
    | "GRADED"
    | "PUBLISHED";
  totalScore?: number;
  confidence?: number;
  sections?: SubmissionSection[];
  createdAt: string;
  updatedAt: string;
}

// API Methods
export const api = {
  // Users
  users: {
    /**
     * Get all teachers
     */
    getTeachers: async (params?: {
      search?: string;
      limit?: number;
      offset?: number;
    }) => {
      const response = await apiClient.get<ApiResponse<User[]>>(
        "/api/users/teachers",
        { params },
      );
      return response.data;
    },

    /**
     * Get user by ID
     */
    getById: async (userId: string) => {
      const response = await apiClient.get<ApiResponse<User>>(
        `/api/users/${userId}`,
      );
      return response.data;
    },

    /**
     * Get all users with optional filters
     */
    getAll: async (params?: {
      role?: string;
      search?: string;
      limit?: number;
      offset?: number;
    }) => {
      const response = await apiClient.get<ApiResponse<User[]>>("/api/users/", {
        params,
      });
      return response.data;
    },

    /**
     * Get all students
     */
    getStudents: async (params?: {
      search?: string;
      limit?: number;
      offset?: number;
    }) => {
      const response = await apiClient.get<ApiResponse<User[]>>(
        "/api/users/students",
        { params },
      );
      return response.data;
    },

    /**
     * Create a new user
     */
    create: async (data: {
      name: string;
      email: string;
      password: string;
      role: "student" | "teacher" | "admin";
    }) => {
      const response = await apiClient.post<ApiResponse<User>>(
        "/api/users/",
        data,
      );
      return response.data;
    },

    /**
     * Bulk import users from a CSV file
     */
    bulkImport: async (file: File) => {
      const formData = new FormData();
      formData.append("file", file);

      const response = await apiClient.post<
        ApiResponse<{
          success: number;
          failed: number;
          errors: string[];
        }>
      >("/api/users/bulk", formData, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });
      return response.data;
    },
  },

  // Classrooms
  classrooms: {
    /**
     * Get all classrooms
     */
    getAll: async (params?: {
      instructor_id?: string;
      major?: string;
      academic_year?: string;
      limit?: number;
      offset?: number;
    }) => {
      const response = await apiClient.get<ApiResponse<Classroom[]>>(
        "/api/classrooms/",
        { params },
      );
      return response.data;
    },

    /**
     * Get classroom by ID
     */
    getById: async (classroomId: string) => {
      const response = await apiClient.get<ApiResponse<Classroom>>(
        `/api/classrooms/${classroomId}`,
      );
      return response.data;
    },

    /**
     * Create new classroom
     */
    create: async (data: {
      name: string;
      description?: string;
      major?: string;
      academic_year: string;
      instructor_id: string;
    }) => {
      const response = await apiClient.post<ApiResponse<Classroom>>(
        "/api/classrooms/",
        data,
      );
      return response.data;
    },

    /**
     * Get classroom students
     */
    getStudents: async (classroomId: string) => {
      const response = await apiClient.get<ApiResponse<ClassroomStudent[]>>(
        `/api/classrooms/${classroomId}/students`,
      );
      return response.data;
    },

    /**
     * Get classroom exams
     */
    getExams: async (classroomId: string) => {
      const response = await apiClient.get<ApiResponse<Exam[]>>(
        `/api/classrooms/${classroomId}/exams`,
      );
      return response.data;
    },

    /**
     * Enroll a student in a classroom
     */
    enrollStudent: async (
      classroomId: string,
      data: {
        exam_number: number;
        student_id?: string;
        name?: string;
        email?: string;
      },
    ) => {
      const response = await apiClient.post<ApiResponse<ClassroomStudent>>(
        `/api/classrooms/${classroomId}/enroll`,
        data,
      );
      return response.data;
    },

    /**
     * Remove a student from a classroom
     */
    unenrollStudent: async (classroomId: string, studentId: string) => {
      const response = await apiClient.delete<ApiResponse<void>>(
        `/api/classrooms/${classroomId}/students/${studentId}`,
      );
      return response.data;
    },

    /**
     * Bulk enroll students from a CSV file
     */
    bulkEnrollStudents: async (classroomId: string, file: File) => {
      const formData = new FormData();
      formData.append("file", file);
      const response = await apiClient.post<
        ApiResponse<{
          success: number;
          failed: number;
          errors: string[];
        }>
      >(`/api/classrooms/${classroomId}/students/import`, formData, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });
      return response.data;
    },
  },

  // Exams
  exams: {
    /**
     * Create a new exam
     */
    create: async (data: {
      classroom_id: string;
      title: string;
      type: "qcm" | "written";
      grading_criteria?: string;
      total_score?: number;
      file?: File;
    }) => {
      const formData = new FormData();
      formData.append("classroom_id", data.classroom_id);
      formData.append("title", data.title);
      formData.append("type", data.type);
      if (data.grading_criteria) {
        formData.append("grading_criteria", data.grading_criteria);
      }
      if (data.total_score !== undefined) {
        formData.append("total_score", data.total_score.toString());
      }
      if (data.file) {
        formData.append("file", data.file);
      }

      const response = await apiClient.post<ApiResponse<Exam>>(
        "/api/exams/",
        formData,
        {
          headers: {
            "Content-Type": "multipart/form-data",
          },
          timeout: 120_000,
        },
      );
      return response.data;
    },

    /**
     * Get exam by ID
     */
    getById: async (examId: string, includeStructure: boolean = false) => {
      const response = await apiClient.get<ApiResponse<Exam>>(
        `/api/exams/${examId}`,
        {
          params: { include_structure: includeStructure },
        },
      );
      return response.data;
    },

    /**
     * Delete an exam
     */
    delete: async (examId: string) => {
      const response = await apiClient.delete<ApiResponse<void>>(
        `/api/exams/${examId}`,
      );
      return response.data;
    },

    /**
     * Get submissions for an exam
     */
    getSubmissions: async (examId: string) => {
      const response = await apiClient.get<ApiResponse<Submission[]>>(
        `/api/exams/${examId}/submissions`,
      );
      return response.data;
    },

    exportResults: async (examId: string) => {
      const response = await apiClient.get<Blob>(
        `/api/exams/${examId}/export.xlsx`,
        { responseType: "blob" },
      );
      return response.data;
    },

    /**
     * Update a specific question in an exam
     */
    updateQuestion: async (
      examId: string,
      questionId: string,
      data: {
        options?: Array<{ id: string; text: string; isCorrect?: boolean }>;
        text?: string;
        points?: number;
        expectedAnswer?: string;
        questionType?: string;
      },
    ) => {
      const response = await apiClient.patch<ApiResponse<Question>>(
        `/api/exams/${examId}/questions/${questionId}`,
        data,
      );
      return response.data;
    },
  },

  // Submissions
  submissions: {
    /**
     * Upload a student submission
     */
    upload: async (data: {
      examId: string;
      studentId: string;
      file: File;
    }) => {
      const formData = new FormData();
      formData.append("exam_id", data.examId);
      formData.append("student_id", data.studentId);
      formData.append("file", data.file);

      const response = await apiClient.post<ApiResponse<Submission>>(
        "/api/submissions/",
        formData,
        {
          headers: {
            "Content-Type": "multipart/form-data",
          },
          timeout: 120_000,
        },
      );
      return response.data;
    },

    /**
     * Get submission by ID with answers
     */
    getById: async (submissionId: string) => {
      const response = await apiClient.get<ApiResponse<Submission>>(
        `/api/submissions/${submissionId}`,
      );
      return response.data;
    },

    getMine: async () => {
      const response = await apiClient.get<ApiResponse<Array<{
        id: string;
        examId: string;
        examTitle: string;
        status: "PUBLISHED" | "PENDING_PUBLICATION";
        totalScore: number | null;
        examTotalScore: number | null;
        createdAt: string | null;
        updatedAt: string | null;
      }>>>("/api/submissions/mine");
      return response.data;
    },

    validateTranscription: async (
      submissionId: string,
      transcript?: string,
    ) => {
      const response = await apiClient.post<ApiResponse<Submission>>(
        `/api/submissions/${submissionId}/transcription/validate`,
        transcript === undefined ? {} : { transcript },
      );
      return response.data;
    },

    updateGrade: async (
      submissionId: string,
      grades: Array<{ questionId: string; score: number; feedback: string }>,
    ) => {
      const response = await apiClient.patch<ApiResponse<Submission>>(
        `/api/submissions/${submissionId}/grade`,
        { grades },
      );
      return response.data;
    },

    publishGrade: async (submissionId: string) => {
      const response = await apiClient.post<ApiResponse<Submission>>(
        `/api/submissions/${submissionId}/publish`,
      );
      return response.data;
    },

    /**
     * Delete a submission
     */
    delete: async (submissionId: string) => {
      const response = await apiClient.delete<ApiResponse<void>>(
        `/api/submissions/${submissionId}`,
      );
      return response.data;
    },
  },

  // Health check
  health: async () => {
    const response = await apiClient.get("/health");
    return response.data;
  },

  // Dashboard
  dashboard: {
    /**
     * Get dashboard statistics
     */
    getStats: async () => {
      const response = await apiClient.get<
        ApiResponse<{
          classrooms: number;
          exams?: number;
          pendingReviews?: number;
          students?: number;
          submissions?: number;
          graded?: number;
          averageScore?: number;
        }>
      >("/api/dashboard/stats");
      return response.data;
    },

    /**
     * Get recent activity
     */
    getRecentActivity: async () => {
      const response = await apiClient.get<
        ApiResponse<
          Array<{
            id: string;
            type: string;
            title: string;
            description: string;
            timestamp: string;
            status: string;
            link: string;
          }>
        >
      >("/api/dashboard/recent-activity");
      return response.data;
    },

    /**
     * Get recent exams
     */
    getRecentExams: async () => {
      const response = await apiClient.get<ApiResponse<Exam[]>>(
        "/api/dashboard/recent-exams",
      );
      return response.data;
    },
  },
};

export default api;
