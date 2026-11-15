import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Classroom } from "@/lib/api-client";
import { BookOpen, MoreVertical, Users } from "lucide-react";
import Link from "next/link";

interface ClassroomCardProps {
  classroom: Classroom;
  majorOptions: Array<{ value: string; label: string }>;
  onEdit: (id: string) => void;
  onDelete: (id: string) => void;
}

export function ClassroomCard({
  classroom,
  majorOptions,
  onEdit,
  onDelete,
}: ClassroomCardProps) {
  return (
    <Card className="hover:shadow-lg transition-shadow">
      <CardHeader>
        <div className="flex items-start justify-between">
          <div className="space-y-1 flex-1">
            <CardTitle className="text-xl">{classroom.name}</CardTitle>
            <CardDescription className="line-clamp-2">
              {classroom.description}
            </CardDescription>
          </div>
          <DropdownMenu>
            <DropdownMenuTrigger
              render={
                <Button variant="ghost" size="icon" className="h-8 w-8" />
              }
            >
              <MoreVertical className="h-4 w-4" />
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem onClick={() => onEdit(classroom.id)}>
                Edit
              </DropdownMenuItem>
              <DropdownMenuItem
                render={<Link href={`/dashboard/classrooms/${classroom.id}`} />}
              >
                View Details
              </DropdownMenuItem>
              <DropdownMenuItem
                className="text-destructive"
                onClick={() => onDelete(classroom.id)}
              >
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </CardHeader>
      <CardContent>
        <div className="flex gap-4">
          <div className="flex items-center gap-1">
            <Users className="h-4 w-4 text-muted-foreground" />
            <span className="text-xs font-medium">
              {classroom.studentsCount}
            </span>
            <span className="text-xs text-muted-foreground">students</span>
          </div>
          <div className="flex items-center gap-1">
            <BookOpen className="h-4 w-4 text-muted-foreground" />
            <span className="text-xs font-medium">{classroom.examsCount}</span>
            <span className="text-xs text-muted-foreground">exams</span>
          </div>
        </div>
        <div className="mt-4 pt-4 border-t flex flex-wrap gap-2 items-center">
          {classroom.major && (
            <Badge variant="outline" className="text-xs">
              {majorOptions.find((m) => m.value === classroom.major)?.label ||
                classroom.major}
            </Badge>
          )}
          <Badge variant="outline" className="text-xs">
            {classroom.academicYear}
          </Badge>
        </div>
      </CardContent>
    </Card>
  );
}
