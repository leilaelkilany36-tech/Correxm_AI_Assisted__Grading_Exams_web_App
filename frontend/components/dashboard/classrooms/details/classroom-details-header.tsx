"use client";

import { ChevronLeft, MoreVertical, Settings, Calendar } from "lucide-react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { Heading } from "@/components/ui/page-header";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";

interface ClassroomDetailsHeaderProps {
  classroom: {
    name: string;
    description: string;
    major: string;
    academicYear: string;
    createdAt: string;
  };
}

const majorLabels = {
  IL: "Ingénierie Logicielle",
  SDBDIA: "Science des Données, Big Data & IA",
  SITCN: "Sécurité IT et Confiance Numérique",
  MGSI: "Management et Gouvernance des SI",
};

export function ClassroomDetailsHeader({ classroom }: ClassroomDetailsHeaderProps) {
  return (
    <div className="flex flex-col gap-y-6">
      {/* Back Button */}
      <Link href="/dashboard/classrooms">
        <Button variant="ghost" size="sm" className="gap-2">
          <ChevronLeft className="h-4 w-4" />
          Back to Classrooms
        </Button>
      </Link>

      {/* Header */}
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="space-y-2 flex-1">
          <Heading
            title={classroom.name}
            description={classroom.description}
          />
          <div className="flex flex-wrap gap-2 items-center">
            <Badge variant="outline" className="text-xs">
              {majorLabels[classroom.major as keyof typeof majorLabels] || classroom.major}
            </Badge>
            <Badge variant="outline" className="text-xs">
              {classroom.academicYear}
            </Badge>
            <Separator orientation="vertical" className="h-4" />
            <div className="flex items-center gap-1 text-sm text-muted-foreground">
              <Calendar className="h-3.5 w-3.5" />
              <span>Created {new Date(classroom.createdAt).toLocaleDateString()}</span>
            </div>
          </div>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm">
            <Settings className="h-4 w-4 mr-2" />
            Settings
          </Button>
          <DropdownMenu>
            <DropdownMenuTrigger render={<Button variant="outline" size="icon-sm" />}>
              <MoreVertical className="h-4 w-4" />
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem>Edit Classroom</DropdownMenuItem>
              <DropdownMenuItem>Export Data</DropdownMenuItem>
              <DropdownMenuItem className="text-destructive">
                Delete Classroom
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>
    </div>
  );
}
