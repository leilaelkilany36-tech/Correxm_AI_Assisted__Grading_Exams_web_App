import { Card, CardContent } from "@/components/ui/card";
import { BookOpen, Users, GraduationCap } from "lucide-react";

interface ClassroomStatsProps {
  classroomCount: string | number;
  studentCount: string | number;
  examCount: string | number;
}

export function ClassroomStats({
  classroomCount,
  studentCount,
  examCount,
}: ClassroomStatsProps) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {/* Classrooms Card - Emerald Theme */}
      <Card className="group relative overflow-hidden border-0 bg-gradient-to-br from-emerald-800 via-emerald-700 to-teal-700 dark:from-emerald-700 dark:via-emerald-800 dark:to-teal-800 transition-all hover:shadow-xl hover:shadow-emerald-500/20 dark:hover:shadow-emerald-500/10">
        <div className="absolute inset-0 bg-[url('/grid.svg')] opacity-10" />
        <CardContent className="relative">
          <div className="flex items-start justify-between mb-4">
            <div className="rounded-xl bg-white/20 p-3 backdrop-blur-sm ring-1 ring-white/30">
              <BookOpen className="h-6 w-6 text-white" strokeWidth={2.5} />
            </div>
            <div className="rounded-full bg-white/20 px-3 py-1 text-xs font-medium text-white backdrop-blur-sm">
              Active
            </div>
          </div>
          <div className="space-y-1">
            <p className="text-sm font-medium text-emerald-50">
              Total Classrooms
            </p>
            <p className="text-4xl font-bold text-white tracking-tight">
              {classroomCount}
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Students Card - Violet Theme */}
      <Card className="group relative overflow-hidden border-0 bg-gradient-to-br from-sky-800 via-sky-700 to-indigo-700 dark:from-sky-700 dark:via-sky-800 dark:to-indigo-800 transition-all hover:shadow-xl hover:shadow-sky-500/20 dark:hover:shadow-sky-500/10">
        <div className="absolute inset-0 bg-[url('/grid.svg')] opacity-10" />
        <CardContent className="relative">
          <div className="flex items-start justify-between mb-4">
            <div className="rounded-xl bg-white/20 p-3 backdrop-blur-sm ring-1 ring-white/30">
              <Users className="h-6 w-6 text-white" strokeWidth={2.5} />
            </div>
            <div className="rounded-full bg-white/20 px-3 py-1 text-xs font-medium text-white backdrop-blur-sm">
              Enrolled
            </div>
          </div>
          <div className="space-y-1">
            <p className="text-sm font-medium text-sky-50">Total Students</p>
            <p className="text-4xl font-bold text-white tracking-tight">
              {studentCount}
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Exams Card - Amber Theme */}
      <Card className="group relative overflow-hidden border-0 bg-gradient-to-br from-amber-800 via-orange-700 to-red-700 dark:from-amber-700 dark:via-orange-800 dark:to-red-800 transition-all hover:shadow-xl hover:shadow-amber-500/20 dark:hover:shadow-amber-500/10 sm:col-span-2 lg:col-span-1">
        <div className="absolute inset-0 bg-[url('/grid.svg')] opacity-10" />
        <CardContent className="relative">
          <div className="flex items-start justify-between mb-4">
            <div className="rounded-xl bg-white/20 p-3 backdrop-blur-sm ring-1 ring-white/30">
              <GraduationCap className="h-6 w-6 text-white" strokeWidth={2.5} />
            </div>
            <div className="rounded-full bg-white/20 px-3 py-1 text-xs font-medium text-white backdrop-blur-sm">
              Created
            </div>
          </div>
          <div className="space-y-1">
            <p className="text-sm font-medium text-amber-50">Total Exams</p>
            <p className="text-4xl font-bold text-white tracking-tight">
              {examCount}
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
