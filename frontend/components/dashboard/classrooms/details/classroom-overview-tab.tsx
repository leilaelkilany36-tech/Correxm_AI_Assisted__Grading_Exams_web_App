"use client";

import Link from "next/link";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle,
} from "@/components/ui/empty";

interface Student {
  id: string;
  name: string;
  email: string;
  image?: string;
  averageScore: number;
  submissionsCount: number;
}

interface Exam {
  id: string;
  title: string;
  type: "qcm" | "written";
  submissionsCount?: number;
  createdAt: string;
}

interface ClassroomOverviewTabProps {
  classroomId: string;
  students: Student[];
  exams: Exam[];
  totalStudents: number;
}

export function ClassroomOverviewTab({
  classroomId,
  students,
  exams,
  totalStudents,
}: ClassroomOverviewTabProps) {
  const getTypeBadgeVariant = (type: string) => {
    switch (type) {
      case "qcm":
        return "indigo";
      case "written":
        return "purple";
      default:
        return "secondary";
    }
  };

  return (
    <div className="grid gap-4 md:grid-cols-2 mt-6">
      {/* Recent Students */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-3">
          <CardTitle className="text-base">Recent Students</CardTitle>
          {students.length > 0 && (
            <Button
              variant="ghost"
              size="sm"
              nativeButton={false}
              render={
                <Link
                  href={`/dashboard/classrooms/${classroomId}?tab=students`}
                />
              }
            >
              View All
            </Button>
          )}
        </CardHeader>
        <CardContent>
          {students.length === 0 ? (
            <Empty className="py-6 border-none">
              <EmptyHeader>
                <EmptyTitle className="text-sm">No students yet</EmptyTitle>
                <EmptyDescription className="text-xs">
                  Enroll students to see them here.
                </EmptyDescription>
              </EmptyHeader>
            </Empty>
          ) : (
            <div className="space-y-4">
              {students.slice(0, 5).map((student) => (
                <div key={student.id} className="flex items-center gap-3">
                  <Avatar className="h-9 w-9">
                    <AvatarImage src={student.image} alt={student.name} />
                    <AvatarFallback>
                      {student.name
                        .split(" ")
                        .map((n) => n[0])
                        .join("")}
                    </AvatarFallback>
                  </Avatar>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium truncate">
                      {student.name}
                    </p>
                    <p className="text-xs text-muted-foreground truncate">
                      {student.email}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-medium">
                      {student.averageScore}%
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {student.submissionsCount} submissions
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Recent Exams */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-3">
          <CardTitle className="text-base">Recent Exams</CardTitle>
          {exams.length > 0 && (
            <Button
              variant="ghost"
              size="sm"
              nativeButton={false}
              render={
                <Link href={`/dashboard/classrooms/${classroomId}?tab=exams`} />
              }
            >
              View All
            </Button>
          )}
        </CardHeader>
        <CardContent>
          {exams.length === 0 ? (
            <Empty className="py-6 border-none">
              <EmptyHeader>
                <EmptyTitle className="text-sm">No exams yet</EmptyTitle>
                <EmptyDescription className="text-xs">
                  Create exams to see them here.
                </EmptyDescription>
              </EmptyHeader>
            </Empty>
          ) : (
            <div className="space-y-4">
              {exams.slice(0, 5).map((exam) => (
                <div key={exam.id} className="space-y-1">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate">
                        {exam.title}
                      </p>
                      <p className="text-xs text-muted-foreground line-clamp-1">
                        Created on{" "}
                        {new Date(exam.createdAt).toLocaleDateString()}
                      </p>
                    </div>
                    <Badge
                      variant={getTypeBadgeVariant(exam.type)}
                      className="text-[10px] px-1.5 py-0 uppercase"
                    >
                      {exam.type}
                    </Badge>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-muted-foreground">
                    <span>
                      {exam.submissionsCount || 0}/{totalStudents} submissions
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
