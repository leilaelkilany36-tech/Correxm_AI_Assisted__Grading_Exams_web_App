"use client";

import { Users, BookOpen, FileText, Clock } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";

interface ClassroomDetailsStatsProps {
  studentsCount: number;
  examsCount: number;
  avgSubmissions: number | string;
  avgScore: number | string;
}

export function ClassroomDetailsStats({
  studentsCount,
  examsCount,
  avgSubmissions,
  avgScore,
}: ClassroomDetailsStatsProps) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <Card>
        <CardContent>
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <p className="text-sm font-medium text-muted-foreground">
                Total Students
              </p>
              <p className="text-3xl font-bold tracking-tight">
                {studentsCount}
              </p>
            </div>
            <div className="h-12 w-12 rounded-full bg-sky-500/10 flex items-center justify-center">
              <Users className="h-6 w-6 text-sky-500" />
            </div>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardContent>
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <p className="text-sm font-medium text-muted-foreground">
                Total Exams
              </p>
              <p className="text-3xl font-bold tracking-tight">{examsCount}</p>
            </div>
            <div className="h-12 w-12 rounded-full bg-purple-500/10 flex items-center justify-center">
              <BookOpen className="h-6 w-6 text-purple-500" />
            </div>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardContent>
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <p className="text-sm font-medium text-muted-foreground">
                Avg Submissions
              </p>
              <p className="text-3xl font-bold tracking-tight">
                {avgSubmissions}
              </p>
            </div>
            <div className="h-12 w-12 rounded-full bg-orange-500/10 flex items-center justify-center">
              <FileText className="h-6 w-6 text-orange-500" />
            </div>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardContent>
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <p className="text-sm font-medium text-muted-foreground">
                Avg Score
              </p>
              <p className="text-3xl font-bold tracking-tight">{avgScore}</p>
            </div>
            <div className="h-12 w-12 rounded-full bg-green-500/10 flex items-center justify-center">
              <Clock className="h-6 w-6 text-green-500" />
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
