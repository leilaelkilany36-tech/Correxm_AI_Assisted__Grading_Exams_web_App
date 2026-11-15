import { Card, CardContent } from "@/components/ui/card";
import { Users, ShieldCheck, GraduationCap, ShieldAlert } from "lucide-react";

interface UserStatsProps {
  totalUsers: string | number;
  teacherCount: string | number;
  studentCount: string | number;
  adminCount: string | number;
}

export function UserStats({
  totalUsers,
  teacherCount,
  studentCount,
  adminCount,
}: UserStatsProps) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {/* Total Users Card - Slate/Zinc (Professional) */}
      <Card className="group relative overflow-hidden border-0 bg-gradient-to-br from-slate-800 via-slate-700 to-zinc-700 dark:from-slate-900 dark:via-slate-800 dark:to-zinc-800 transition-all hover:shadow-xl hover:shadow-slate-500/20">
        <div className="absolute inset-0 bg-[url('/grid.svg')] opacity-10" />
        <CardContent className="relative">
          <div className="flex items-start justify-between mb-4">
            <div className="rounded-xl bg-white/20 p-3 backdrop-blur-sm ring-1 ring-white/30">
              <Users className="h-6 w-6 text-white" strokeWidth={2.5} />
            </div>
            <div className="rounded-full bg-white/20 px-3 py-1 text-xs font-medium text-white backdrop-blur-sm">
              Total
            </div>
          </div>
          <div className="space-y-1">
            <p className="text-sm font-medium text-slate-100">Total Users</p>
            <p className="text-4xl font-bold text-white tracking-tight">
              {totalUsers}
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Admins Card - Rose/Red (Authority) */}
      <Card className="group relative overflow-hidden border-0 bg-gradient-to-br from-rose-800 via-rose-700 to-red-700 dark:from-rose-900 dark:via-rose-800 dark:to-red-800 transition-all hover:shadow-xl hover:shadow-rose-500/20">
        <div className="absolute inset-0 bg-[url('/grid.svg')] opacity-10" />
        <CardContent className="relative">
          <div className="flex items-start justify-between mb-4">
            <div className="rounded-xl bg-white/20 p-3 backdrop-blur-sm ring-1 ring-white/30">
              <ShieldAlert className="h-6 w-6 text-white" strokeWidth={2.5} />
            </div>
            <div className="rounded-full bg-white/20 px-3 py-1 text-xs font-medium text-white backdrop-blur-sm">
              Admin
            </div>
          </div>
          <div className="space-y-1">
            <p className="text-sm font-medium text-rose-100">Administrators</p>
            <p className="text-4xl font-bold text-white tracking-tight">
              {adminCount}
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Teachers Card - Amber/Orange Theme (Trust) */}
      <Card className="group relative overflow-hidden border-0 bg-gradient-to-br from-amber-800 via-amber-700 to-orange-700 dark:from-amber-900 dark:via-amber-800 dark:to-orange-800 transition-all hover:shadow-xl hover:shadow-amber-500/20">
        <div className="absolute inset-0 bg-[url('/grid.svg')] opacity-10" />
        <CardContent className="relative">
          <div className="flex items-start justify-between mb-4">
            <div className="rounded-xl bg-white/20 p-3 backdrop-blur-sm ring-1 ring-white/30">
              <ShieldCheck className="h-6 w-6 text-white" strokeWidth={2.5} />
            </div>
            <div className="rounded-full bg-white/20 px-3 py-1 text-xs font-medium text-white backdrop-blur-sm">
              Staff
            </div>
          </div>
          <div className="space-y-1">
            <p className="text-sm font-medium text-amber-100">Teachers</p>
            <p className="text-4xl font-bold text-white tracking-tight">
              {teacherCount}
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Students Card - Emerald/Teal (Growth) */}
      <Card className="group relative overflow-hidden border-0 bg-gradient-to-br from-emerald-800 via-emerald-700 to-teal-700 dark:from-emerald-900 dark:via-emerald-800 dark:to-teal-800 transition-all hover:shadow-xl hover:shadow-emerald-500/20">
        <div className="absolute inset-0 bg-[url('/grid.svg')] opacity-10" />
        <CardContent className="relative">
          <div className="flex items-start justify-between mb-4">
            <div className="rounded-xl bg-white/20 p-3 backdrop-blur-sm ring-1 ring-white/30">
              <GraduationCap className="h-6 w-6 text-white" strokeWidth={2.5} />
            </div>
            <div className="rounded-full bg-white/20 px-3 py-1 text-xs font-medium text-white backdrop-blur-sm">
              Learners
            </div>
          </div>
          <div className="space-y-1">
            <p className="text-sm font-medium text-emerald-100">Students</p>
            <p className="text-4xl font-bold text-white tracking-tight">
              {studentCount}
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
