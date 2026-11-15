"use client";

import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ClassroomDetailsHeader } from "@/components/dashboard/classrooms/details/classroom-details-header";
import { InstructorCard } from "@/components/dashboard/classrooms/details/instructor-card";
import { ClassroomDetailsStats } from "@/components/dashboard/classrooms/details/classroom-details-stats";
import { ClassroomOverviewTab } from "@/components/dashboard/classrooms/details/classroom-overview-tab";
import { ClassroomStudentsTable } from "@/components/dashboard/classrooms/details/classroom-students-table";
import { ClassroomExamsGrid } from "@/components/dashboard/classrooms/details/classroom-exams-grid";
import { useQueryState } from "nuqs";
import { api } from "@/lib/api-client";
import { Skeleton } from "@/components/ui/skeleton";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { AlertCircle } from "lucide-react";

export default function ClassroomDetailsPage() {
  const params = useParams();
  const classroomId = params.id as string;

  const [activeTab, setActiveTab] = useQueryState("tab", {
    defaultValue: "overview",
  });

  const {
    data: classroomResponse,
    isLoading: isLoadingClassroom,
    error: classroomError,
  } = useQuery({
    queryKey: ["classroom", classroomId],
    queryFn: () => api.classrooms.getById(classroomId),
  });

  const { data: studentsResponse, isLoading: isLoadingStudents } = useQuery({
    queryKey: ["classroom-students", classroomId],
    queryFn: () => api.classrooms.getStudents(classroomId),
  });

  const { data: examsResponse, isLoading: isLoadingExams } = useQuery({
    queryKey: ["classroom-exams", classroomId],
    queryFn: () => api.classrooms.getExams(classroomId),
  });

  const isLoading = isLoadingClassroom || isLoadingStudents || isLoadingExams;
  const classroom = classroomResponse?.data;
  const students = studentsResponse?.data || [];
  const exams = examsResponse?.data || [];

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="space-y-2">
          <Skeleton className="h-8 w-1/4" />
          <Skeleton className="h-4 w-1/2" />
        </div>
        <Skeleton className="h-[120px] w-full" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[...Array(4)].map((_, i) => (
            <Skeleton key={i} className="h-24 w-full" />
          ))}
        </div>
        <Skeleton className="h-[400px] w-full" />
      </div>
    );
  }

  if (classroomError || !classroom) {
    return (
      <Alert variant="destructive">
        <AlertCircle className="h-4 w-4" />
        <AlertTitle>Error</AlertTitle>
        <AlertDescription>
          Failed to load classroom details. Please try again later.
        </AlertDescription>
      </Alert>
    );
  }

  // Calculate stats
  const avgScore = students.length
    ? (students.reduce((acc, s) => acc + s.averageScore, 0) / students.length).toFixed(1)
    : 0;
  
  const avgSubmissions = students.length
    ? (students.reduce((acc, s) => acc + s.submissionsCount, 0) / students.length).toFixed(1)
    : 0;

  return (
    <div className="space-y-6">
      <ClassroomDetailsHeader
        classroom={{
          name: classroom.name,
          description: classroom.description || "",
          major: classroom.major || "",
          academicYear: classroom.academicYear,
          createdAt: classroom.createdAt,
        }}
      />

      {classroom.instructor && (
        <InstructorCard
          instructor={{
            name: classroom.instructor.name,
            email: classroom.instructor.email,
            image: classroom.instructor.image,
          }}
        />
      )}

      <ClassroomDetailsStats
        studentsCount={classroom.studentsCount || 0}
        examsCount={classroom.examsCount || 0}
        avgSubmissions={avgSubmissions}
        avgScore={`${avgScore}%`}
      />

      <Tabs value={activeTab} onValueChange={(value) => setActiveTab(value)}>
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="students">Students</TabsTrigger>
          <TabsTrigger value="exams">Exams</TabsTrigger>
        </TabsList>

        <TabsContent value="overview">
          <ClassroomOverviewTab
            classroomId={classroomId}
            students={students}
            exams={exams}
            totalStudents={classroom.studentsCount || 0}
          />
        </TabsContent>

        <TabsContent value="students">
          <ClassroomStudentsTable
            students={students}
            classroomId={classroomId}
          />
        </TabsContent>

        <TabsContent value="exams">
          <ClassroomExamsGrid
            exams={exams}
            studentsCount={classroom.studentsCount || 0}
            classroomId={classroomId}
          />
        </TabsContent>
      </Tabs>
    </div>
  );
}
