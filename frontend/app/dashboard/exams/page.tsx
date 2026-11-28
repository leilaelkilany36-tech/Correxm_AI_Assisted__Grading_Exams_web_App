"use client";

import Link from "next/link";
import type { Route } from "next";
import { useQuery, useQueries } from "@tanstack/react-query";
import api from "@/lib/api-client";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

export default function ExamsPage() {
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

  const isLoading = isPending || examQueries.some((q) => q.isPending);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Exams</h1>
        <p className="text-muted-foreground">
          All exams across your classrooms
        </p>
      </div>

      {isLoading ? (
        <Skeleton className="h-40 w-full" />
      ) : classrooms.length === 0 ? (
        <p className="text-muted-foreground">No classrooms yet.</p>
      ) : (
        classrooms.map((classroom, index) => {
          const exams = examQueries[index]?.data ?? [];
          return (
            <Card key={classroom.id}>
              <CardHeader>
                <CardTitle>{classroom.name}</CardTitle>
                <CardDescription>{exams.length} exam(s)</CardDescription>
              </CardHeader>
              <CardContent className="space-y-2">
                {exams.length === 0 ? (
                  <p className="text-sm text-muted-foreground">
                    No exams in this classroom.
                  </p>
                ) : (
                  exams.map((exam) => (
                    <Link
                      key={exam.id}
                      href={
                        `/dashboard/classrooms/${classroom.id}/exams/${exam.id}` as Route
                      }
                      className="flex items-center justify-between rounded-md border p-3 hover:bg-muted"
                    >
                      <div>
                        <p className="font-medium">{exam.title}</p>
                        <p className="text-xs text-muted-foreground">
                          {new Date(exam.createdAt).toLocaleDateString()} ·{" "}
                          {exam.submissionsCount ?? 0} submission(s)
                        </p>
                      </div>
                      <Badge>{exam.type === "qcm" ? "QCM" : "Written"}</Badge>
                    </Link>
                  ))
                )}
              </CardContent>
            </Card>
          );
        })
      )}
    </div>
  );
}