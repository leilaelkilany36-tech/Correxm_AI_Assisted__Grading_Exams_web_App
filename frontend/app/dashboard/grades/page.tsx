"use client";

import Link from "next/link";
import type { Route } from "next";
import { useQuery, useQueries } from "@tanstack/react-query";
import api from "@/lib/api-client";
import { authClient } from "@/lib/auth-client";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

export default function GradesPage() {
  const { data: session } = authClient.useSession();
  const isStudent = session?.user?.role === "student";
  const myGradesQuery = useQuery({
    queryKey: ["my-published-grades"],
    queryFn: async () => (await api.submissions.getMine()).data ?? [],
    enabled: isStudent,
  });
  const { data: classrooms = [], isPending } = useQuery({
    queryKey: ["classrooms"],
    queryFn: async () => {
      const response = await api.classrooms.getAll();
      return response.data ?? [];
    },
  });

  const examQueries = useQueries({
    queries: classrooms.map((classroom) => ({
      queryKey: ["classroom-exams", classroom.id],
      queryFn: async () => {
        const response = await api.classrooms.getExams(classroom.id);
        return response.data ?? [];
      },
    })),
  });

  const exams = classrooms.flatMap((classroom, i) =>
    (examQueries[i]?.data ?? []).map((exam) => ({ classroom, exam })),
  );

  const submissionQueries = useQueries({
    queries: exams.map(({ exam }) => ({
      queryKey: ["exam-submissions", exam.id],
      queryFn: async () => {
        const response = await api.exams.getSubmissions(exam.id);
        return response.data ?? [];
      },
      enabled: !isStudent,
    })),
  });

  const isLoading = isStudent ? myGradesQuery.isLoading :
    isPending ||
    examQueries.some((q) => q.isPending) ||
    submissionQueries.some((q) => q.isPending);

  const rows = exams.map(({ classroom, exam }, i) => {
    const submissions = submissionQueries[i]?.data ?? [];
    const graded = submissions.filter(
      (s) => s.status === "GRADED" || s.status === "PUBLISHED",
    );
    const toReview = submissions.filter(
      (s) => s.status === "NEEDS_MANUAL_REVIEW",
    ).length;
    const scores = graded
      .map((s) => s.totalScore)
      .filter((v): v is number => typeof v === "number");
    const average =
      scores.length > 0 ? scores.reduce((a, b) => a + b, 0) / scores.length : null;
    return {
      classroom,
      exam,
      total: submissions.length,
      graded: graded.length,
      toReview,
      average,
    };
  });

  if (isStudent) {
    const grades = myGradesQuery.data ?? [];
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">My grades</h1>
          <p className="text-muted-foreground">Scores appear here after the teacher publishes them.</p>
        </div>
        {isLoading ? <Skeleton className="h-40 w-full" /> : grades.length === 0 ? (
          <p className="text-muted-foreground">No submissions yet.</p>
        ) : (
          <Table>
            <TableHeader><TableRow><TableHead>Exam</TableHead><TableHead>Status</TableHead><TableHead>Score</TableHead><TableHead>Submitted</TableHead></TableRow></TableHeader>
            <TableBody>
              {grades.map((grade) => (
                <TableRow key={grade.id}>
                  <TableCell><Link className="font-medium hover:underline" href={`/dashboard/submissions/${grade.id}` as Route}>{grade.examTitle}</Link></TableCell>
                  <TableCell>{grade.status === "PUBLISHED" ? "Published" : "Awaiting results"}</TableCell>
                  <TableCell>{grade.totalScore !== null ? `${grade.totalScore} / ${grade.examTotalScore}` : "—"}</TableCell>
                  <TableCell>{grade.createdAt ? new Date(grade.createdAt).toLocaleDateString() : "—"}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Grades</h1>
        <p className="text-muted-foreground">Results per exam</p>
      </div>

      {isLoading ? (
        <Skeleton className="h-40 w-full" />
      ) : rows.length === 0 ? (
        <p className="text-muted-foreground">No exams yet.</p>
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Classroom</TableHead>
              <TableHead>Exam</TableHead>
              <TableHead>Submissions</TableHead>
              <TableHead>Graded</TableHead>
              <TableHead>To review</TableHead>
              <TableHead>Average</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.map((row) => (
              <TableRow key={row.exam.id}>
                <TableCell>{row.classroom.name}</TableCell>
                <TableCell>
                  <Link
                    className="font-medium hover:underline"
                    href={
                      `/dashboard/classrooms/${row.classroom.id}/exams/${row.exam.id}/submissions` as Route
                    }
                  >
                    {row.exam.title}
                  </Link>
                </TableCell>
                <TableCell>{row.total}</TableCell>
                <TableCell>{row.graded}</TableCell>
                <TableCell>{row.toReview}</TableCell>
                <TableCell>
                  {row.average !== null
                    ? `${row.average.toFixed(1)} / ${row.exam.totalScore}`
                    : "—"}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </div>
  );
}
