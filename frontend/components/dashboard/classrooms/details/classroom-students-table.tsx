"use client";

import { useState } from "react";
import { Eye, Mail, MoreVertical, Search, Trash2, Users } from "lucide-react";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { EnrollStudentDialog } from "./enroll-student-dialog";
import { ClassroomStudentImportDialog } from "./classroom-student-import-dialog";
import { Input } from "@/components/ui/input";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import api from "@/lib/api-client";
import { toast } from "sonner";
import type { AxiosError } from "axios";

interface Student {
  id: string;
  name: string;
  email: string;
  image?: string;
  enrolledAt: string;
  examNumber: number;
  submissionsCount: number;
  averageScore: number;
}

interface ClassroomStudentsTableProps {
  students: Student[];
  classroomId: string;
}

export function ClassroomStudentsTable({
  students,
  classroomId,
}: ClassroomStudentsTableProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const queryClient = useQueryClient();

  const filteredStudents = students.filter(
    (student) =>
      student.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      student.email.toLowerCase().includes(searchQuery.toLowerCase()) ||
      student.examNumber.toString().includes(searchQuery),
  );

  const { mutate: unenrollStudent, isPending: isUnenrolling } = useMutation({
    mutationFn: (studentId: string) =>
      api.classrooms.unenrollStudent(classroomId, studentId),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["classroom-students", classroomId],
      });
      toast.success("Student removed from classroom");
    },
    onError: (error: AxiosError<{ error?: string }>) => {
      toast.error(error.response?.data?.error || "Failed to remove student");
    },
  });

  return (
    <div className="space-y-4 mt-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h3 className="text-lg font-semibold">Enrolled Students</h3>
          <p className="text-sm text-muted-foreground">
            Manage and view all students in this classroom
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="relative w-full sm:w-64">
            <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search students..."
              className="pl-9"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
          <div className="flex items-center gap-2">
            <ClassroomStudentImportDialog classroomId={classroomId} />
            <EnrollStudentDialog classroomId={classroomId} />
          </div>
        </div>
      </div>

      {students.length === 0 ? (
        <Empty className="py-12">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <Users className="size-6" />
            </EmptyMedia>
            <EmptyTitle>No students yet</EmptyTitle>
            <EmptyDescription>
              There are no students enrolled in this classroom yet.
            </EmptyDescription>
          </EmptyHeader>
          <EmptyContent className="flex items-center gap-2">
            <ClassroomStudentImportDialog classroomId={classroomId} />
            <EnrollStudentDialog classroomId={classroomId} />
          </EmptyContent>
        </Empty>
      ) : (
        <Card className="p-0">
          <CardContent className="px-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="w-16">Exam #</TableHead>
                  <TableHead>Student</TableHead>
                  <TableHead>Email</TableHead>
                  <TableHead className="text-right">Submissions</TableHead>
                  <TableHead className="text-right">Avg Score</TableHead>
                  <TableHead className="text-right">Enrolled</TableHead>
                  <TableHead className="w-12.5"></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredStudents.length === 0 ? (
                  <TableRow>
                    <TableCell
                      colSpan={7}
                      className="h-24 text-center text-muted-foreground"
                    >
                      No students found matching your search.
                    </TableCell>
                  </TableRow>
                ) : (
                  filteredStudents.map((student) => (
                    <TableRow key={student.id}>
                      <TableCell className="font-mono font-medium">
                        {student.examNumber}
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-3">
                          <Avatar className="h-9 w-9">
                            <AvatarImage
                              src={student.image}
                              alt={student.name}
                            />
                            <AvatarFallback>
                              {student.name
                                .split(" ")
                                .map((n) => n[0])
                                .join("")}
                            </AvatarFallback>
                          </Avatar>
                          <span className="font-medium">{student.name}</span>
                        </div>
                      </TableCell>
                      <TableCell className="text-muted-foreground">
                        {student.email}
                      </TableCell>
                      <TableCell className="text-right">
                        {student.submissionsCount}
                      </TableCell>
                      <TableCell className="text-right font-medium">
                        {student.averageScore}%
                      </TableCell>
                      <TableCell className="text-right text-muted-foreground">
                        {new Date(student.enrolledAt).toLocaleDateString()}
                      </TableCell>
                      <TableCell>
                        <DropdownMenu>
                          <DropdownMenuTrigger
                            render={<Button variant="ghost" size="icon-sm" />}
                          >
                            <MoreVertical className="h-4 w-4" />
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end" className={"w-fit"}>
                            <DropdownMenuItem>
                              <Eye className="h-4 w-4" />
                              View Details
                            </DropdownMenuItem>
                            <DropdownMenuItem>
                              <Mail className="h-4 w-4" />
                              Send Message
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              className="text-destructive"
                              onClick={() => {
                                if (
                                  confirm(
                                    `Are you sure you want to remove ${student.name} from this classroom?`,
                                  )
                                ) {
                                  unenrollStudent(student.id);
                                }
                              }}
                              disabled={isUnenrolling}
                            >
                              <Trash2 className="h-4 w-4" />
                              Remove from Classroom
                            </DropdownMenuItem>
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
