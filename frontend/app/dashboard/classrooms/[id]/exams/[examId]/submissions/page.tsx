"use client";

import { useParams } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  Search,
  Filter,
  Download,
  CheckCircle2,
  Clock,
  AlertCircle,
  FileText,
  MoreVertical,
} from "lucide-react";
import Link from "next/link";

import { api } from "@/lib/api-client";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { UploadSubmissionDialog } from "@/components/dashboard/submissions/upload-submission-dialog";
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
import { Skeleton } from "@/components/ui/skeleton";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";

export default function ExamSubmissionsPage() {
  const params = useParams();
  const classroomId = params.id as string;
  const examId = params.examId as string;

  const { data: examResponse, isLoading: isLoadingExam } = useQuery({
    queryKey: ["exam", examId],
    queryFn: () => api.exams.getById(examId),
  });

  const {
    data: submissionsResponse,
    isLoading: isLoadingSubmissions,
    error,
  } = useQuery({
    queryKey: ["exam-submissions", examId],
    queryFn: () => api.exams.getSubmissions(examId),
    refetchInterval: (query) => {
      const submissions = query.state.data?.data || [];
      // Poll while any submission is queued or actively processing.
      const hasProcessing = submissions.some(
        (submission) =>
          submission.status === "PENDING_PROCESSING" ||
          submission.status === "PROCESSING"
      );
      return hasProcessing ? 3000 : false;
    },
  });

  const exam = examResponse?.data;
  const submissions = submissionsResponse?.data || [];
  const exportMutation = useMutation({
    mutationFn: () => api.exams.exportResults(examId),
    onSuccess: (file) => {
      const url = URL.createObjectURL(file);
      const link = document.createElement("a");
      link.href = url;
      link.download = `exam-results-${examId}.xlsx`;
      link.click();
      URL.revokeObjectURL(url);
    },
  });

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "GRADED":
        return (
          <Badge variant="success" className="gap-1">
            <CheckCircle2 className="h-3 w-3" /> Graded
          </Badge>
        );
      case "PENDING_PROCESSING":
      case "PROCESSING":
        return (
          <Badge variant="secondary" className="gap-1">
            <Clock className="h-3 w-3" /> Processing
          </Badge>
        );
      case "TRANSCRIPTION_A_VERIFIER":
        return (
          <Badge variant="warning" className="gap-1">
            <AlertCircle className="h-3 w-3" /> Transcription à vérifier
          </Badge>
        );
      case "NEEDS_MANUAL_REVIEW":
        return (
          <Badge variant="warning" className="gap-1">
            <AlertCircle className="h-3 w-3" /> Review Needed
          </Badge>
        );
      case "FAILED":
        return (
          <Badge variant="destructive" className="gap-1">
            <AlertCircle className="h-3 w-3" /> Failed
          </Badge>
        );
      case "PUBLISHED":
        return (
          <Badge variant="indigo" className="gap-1">
            <CheckCircle2 className="h-3 w-3" /> Published
          </Badge>
        );
      default:
        return <Badge variant="outline">{status}</Badge>;
    }
  };

  if (isLoadingExam || isLoadingSubmissions) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-4">
          <Skeleton className="h-10 w-10 rounded-md" />
          <div className="space-y-2">
            <Skeleton className="h-8 w-64" />
            <Skeleton className="h-4 w-32" />
          </div>
        </div>
        <Skeleton className="h-[400px] w-full rounded-xl" />
      </div>
    );
  }

  if (error || !exam) {
    return (
      <div className="space-y-6">
        <Button
          variant="ghost"
          size="sm"
          className="gap-2"
          nativeButton={false}
          render={<Link href={`/dashboard/classrooms/${classroomId}`} />}
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Classroom
        </Button>
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Error</AlertTitle>
          <AlertDescription>
            Failed to load submissions. Please try again later.
          </AlertDescription>
        </Alert>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div className="flex items-center gap-4">
          <Button
            variant="outline"
            size="icon"
            nativeButton={false}
            render={<Link href={`/dashboard/classrooms/${classroomId}`} />}
          >
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold tracking-tight">
              Submissions: {exam.title}
            </h1>
            <p className="text-muted-foreground">
              Manage and review student submissions for this exam.
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            className="gap-2"
            nativeButton={false}
            render={
              <Link
                href={`/dashboard/classrooms/${classroomId}/exams/${examId}`}
              />
            }
          >
            <FileText className="h-4 w-4" />
            View Exam Paper
          </Button>
          <Button variant="outline" size="sm" className="gap-2" onClick={() => exportMutation.mutate()} disabled={exportMutation.isPending}>
            <Download className="h-4 w-4" />
            {exportMutation.isPending ? "Exporting..." : "Export Results"}
          </Button>
          <UploadSubmissionDialog examId={examId} classroomId={classroomId} />
        </div>
      </div>

      {/* Filters & Search */}
      <Card className="p-4">
        <div className="flex flex-col md:flex-row gap-4 items-center justify-between">
          <div className="relative w-full md:w-96">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input placeholder="Search students..." className="pl-9" />
          </div>
          <div className="flex items-center gap-2 w-full md:w-auto">
            <Button variant="outline" size="sm" className="gap-2">
              <Filter className="h-4 w-4" />
              Filter
            </Button>
          </div>
        </div>
      </Card>

      {/* Submissions Table */}
      <div className="rounded-md border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Student</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Score</TableHead>
              <TableHead>Confidence</TableHead>
              <TableHead>Submitted At</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {submissions.length === 0 ? (
              <TableRow>
                <TableCell
                  colSpan={6}
                  className="h-24 text-center text-muted-foreground"
                >
                  No submissions found for this exam.
                </TableCell>
              </TableRow>
            ) : (
              submissions.map((submission) => (
                <TableRow key={submission.id}>
                  <TableCell>
                    <div className="flex flex-col">
                      <span className="font-medium">
                        {submission.studentName}
                      </span>
                      <span className="text-xs text-muted-foreground">
                        {submission.studentEmail}
                      </span>
                    </div>
                  </TableCell>
                  <TableCell>{getStatusBadge(submission.status)}</TableCell>
                  <TableCell>
                    <span className="font-semibold">
                      {submission.totalScore !== null
                        ? `${submission.totalScore} / ${exam.totalScore}`
                        : "--"}
                    </span>
                  </TableCell>
                  <TableCell>
                    {submission.confidence !== null && submission.confidence !== undefined ? (
                      <div className="flex items-center gap-2">
                        <div className="w-12 h-1.5 bg-muted rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full ${
                              submission.confidence > 0.8
                                ? "bg-green-500"
                                : submission.confidence > 0.5
                                  ? "bg-yellow-500"
                                  : "bg-red-500"
                            }`}
                            style={{ width: `${submission.confidence * 100}%` }}
                          />
                        </div>
                        <span className="text-xs">
                          {(submission.confidence * 100).toFixed(0)}%
                        </span>
                      </div>
                    ) : (
                      "--"
                    )}
                  </TableCell>
                  <TableCell className="text-sm text-muted-foreground">
                    {new Date(submission.createdAt).toLocaleString()}
                  </TableCell>
                  <TableCell className="text-right">
                    {/* <DropdownMenu>
                      <DropdownMenuTrigger
                        render={<Button variant="ghost" size="icon" />}
                      >
                        <MoreHorizontal className="h-4 w-4" />
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuLabel>Actions</DropdownMenuLabel>
                        <DropdownMenuItem
                          className="gap-2"
                          render={
                            <Link
                              href={`/dashboard/submissions/${submission.id}`}
                            />
                          }
                        >
                            View Submission
                        </DropdownMenuItem>
                        <DropdownMenuItem className="gap-2">
                          Manual Grade
                        </DropdownMenuItem>
                        <DropdownMenuSeparator />
                        <DropdownMenuItem className="text-destructive gap-2">
                            Delete Submission
                        </DropdownMenuItem></DropdownMenuContent>
                    </DropdownMenu> */}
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
                            href={`/dashboard/submissions/${submission.id}`}
                          />
                        }
                      >
                        View Submission
                      </DropdownMenuItem>
                      <DropdownMenuItem
                        render={
                          <Link
                            href={`/dashboard/submissions/${submission.id}`}
                          />
                        }
                      >
                        Manual Grade
                      </DropdownMenuItem>
                      <DropdownMenuItem className="text-destructive">
                        Delete Submission
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}

import { Card } from "@/components/ui/card";
