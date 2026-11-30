"use client";

import { useState } from "react";
import { BookOpen, MoreVertical, Plus } from "lucide-react";
import Link from "next/link";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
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
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { ExamCreationDialog } from "./exam-creation-dialog";
import { api } from "@/lib/api-client";

interface Exam {
  id: string;
  title: string;
  type: "qcm" | "written";
  createdAt: string;
  questionsCount?: number;
  submissionsCount?: number;
}

interface ClassroomExamsGridProps {
  exams: Exam[];
  studentsCount: number;
  classroomId: string;
}

export function ClassroomExamsGrid({
  exams,
  studentsCount,
  classroomId,
}: ClassroomExamsGridProps) {
  const queryClient = useQueryClient();
  const [examToDelete, setExamToDelete] = useState<string | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  const handleDeleteExam = async () => {
    if (!examToDelete) return;

    setIsDeleting(true);
    try {
      const response = await api.exams.delete(examToDelete);
      if (response.success) {
        toast.success("Exam deleted successfully");
        // Invalidate and refetch exam-related queries
        await queryClient.invalidateQueries({
          queryKey: ["classroom-exams", classroomId],
        });
        await queryClient.invalidateQueries({
          queryKey: ["classroom", classroomId],
        });
      } else {
        toast.error(response.error || "Failed to delete exam");
      }
    } catch (error) {
      console.error("Error deleting exam:", error);
      toast.error("An error occurred while deleting the exam");
    } finally {
      setIsDeleting(false);
      setExamToDelete(null);
    }
  };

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
    <div className="space-y-4 mt-6">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold">Exams & Assignments</h3>
          <p className="text-sm text-muted-foreground">
            Create and manage exams for this classroom
          </p>
        </div>
        <ExamCreationDialog classroomId={classroomId} />
      </div>

      {exams.length === 0 ? (
        <Empty className="py-12">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <BookOpen className="size-6" />
            </EmptyMedia>
            <EmptyTitle>No exams yet</EmptyTitle>
            <EmptyDescription>
              There are no exams created for this classroom yet.
            </EmptyDescription>
          </EmptyHeader>
          <EmptyContent>
            <ExamCreationDialog
              classroomId={classroomId}
              trigger={
                <Button variant="outline" size="sm" className="gap-2">
                  <Plus className="h-4 w-4" />
                  Create First Exam
                </Button>
              }
            />
          </EmptyContent>
        </Empty>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {exams.map((exam) => (
            <Card key={exam.id} className="hover:shadow-md transition-shadow">
              <CardHeader>
                <div className="flex items-start justify-between gap-2">
                  <CardTitle className="text-base line-clamp-1">
                    {exam.title}
                  </CardTitle>
                  <Badge
                    variant={getTypeBadgeVariant(exam.type)}
                    className="text-xs shrink-0 uppercase"
                  >
                    {exam.type}
                  </Badge>
                </div>
                <CardDescription className="line-clamp-2">
                  Created on {new Date(exam.createdAt).toLocaleDateString()}
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2 text-sm">
                  <div className="flex items-center justify-between">
                    <span className="text-muted-foreground">Questions</span>
                    <span className="font-medium">
                      {exam.questionsCount || 0}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-muted-foreground">Submissions</span>
                    <span className="font-medium">
                      {exam.submissionsCount || 0}/{studentsCount}
                    </span>
                  </div>
                </div>
                <Separator />
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    className="flex-1"
                    nativeButton={false}
                    render={
                      <Link
                        href={`/dashboard/classrooms/${classroomId}/exams/${exam.id}`}
                      />
                    }
                  >
                    View Details
                  </Button>
                  <DropdownMenu>
                    <DropdownMenuTrigger
                      render={<Button variant="outline" size="icon-sm" />}
                    >
                      <MoreVertical className="h-4 w-4" />
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                      <DropdownMenuItem
                        render={
                          <Link
                            href={`/dashboard/classrooms/${classroomId}/exams/${exam.id}`}
                          />
                        }
                      >
                        Edit Exam
                      </DropdownMenuItem>
                      <DropdownMenuItem
                        render={
                          <Link
                            href={`/dashboard/classrooms/${classroomId}/exams/${exam.id}/submissions`}
                          />
                        }
                      >
                        View Submissions
                      </DropdownMenuItem>
                      <DropdownMenuItem>Download Results</DropdownMenuItem>
                      <DropdownMenuItem
                        variant="destructive"
                        onClick={() => setExamToDelete(exam.id)}
                      >
                        Delete Exam
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <AlertDialog
        open={!!examToDelete}
        onOpenChange={(open) => !open && setExamToDelete(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Exam</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete this exam? This action cannot be
              undone. All associated submissions and grades will also be
              permanently deleted.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={isDeleting}>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDeleteExam}
              disabled={isDeleting}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {isDeleting ? "Deleting..." : "Delete"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
