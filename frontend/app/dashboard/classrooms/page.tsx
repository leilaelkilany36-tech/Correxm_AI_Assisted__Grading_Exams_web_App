"use client";

import { useState, useMemo } from "react";
import { Separator } from "@/components/ui/separator";
import { Heading } from "@/components/ui/page-header";
import { ClassroomCard } from "@/components/dashboard/classrooms/classroom-card";
import { ClassroomCreationDialog } from "@/components/dashboard/classrooms/classroom-creation-dialog";
import { ClassroomStats } from "@/components/dashboard/classrooms/classroom-stats";
import { ClassroomFilters } from "@/components/dashboard/classrooms/classroom-filters";
import { ClassroomEmptyState } from "@/components/dashboard/classrooms/classroom-empty_state";
import api from "@/lib/api-client";
import { useQuery } from "@tanstack/react-query";
import { Skeleton } from "@/components/ui/skeleton";

export default function ClassroomsPage() {
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedMajor, setSelectedMajor] = useState<string>("all");
  const [selectedYear, setSelectedYear] = useState<string>("all");

  const {
    data: classroomsData,
    isPending,
    error,
  } = useQuery({
    queryKey: ["classrooms"],
    queryFn: async () => {
      const response = await api.classrooms.getAll();
      return response.data;
    },
  });

  const classrooms = classroomsData || [];

  // Major options from Prisma schema
  const majorOptions = [
    { value: "IL", label: "Ingénierie Logicielle" },
    { value: "SDBDIA", label: "Science des Données, Big Data & IA" },
    { value: "SITCN", label: "Sécurité IT et Confiance Numérique" },
    { value: "MGSI", label: "Management et Gouvernance des SI" },
  ];

  // Extract unique academic years from classrooms
  const academicYears = useMemo(() => {
    const years = Array.from(new Set(classrooms.map((c) => c.academicYear)));
    return years.sort().reverse();
  }, [classrooms]);

  // Filter classrooms based on search and filters
  const filteredClassrooms = useMemo(() => {
    return classrooms.filter((classroom) => {
      const matchesSearch =
        searchQuery === "" ||
        classroom.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        classroom.description
          ?.toLowerCase()
          .includes(searchQuery.toLowerCase());

      const matchesMajor =
        selectedMajor === "all" || classroom.major === selectedMajor;

      const matchesYear =
        selectedYear === "all" || classroom.academicYear === selectedYear;

      return matchesSearch && matchesMajor && matchesYear;
    });
  }, [classrooms, searchQuery, selectedMajor, selectedYear]);

  const hasActiveFilters =
    searchQuery !== "" || selectedMajor !== "all" || selectedYear !== "all";

  const clearFilters = () => {
    setSearchQuery("");
    setSelectedMajor("all");
    setSelectedYear("all");
  };

  const handleDeleteClassroom = (classroomId: string) => {
    // TODO: Implement classroom deletion logic
    console.log("Deleting classroom:", classroomId);
  };

  const handleEditClassroom = (classroomId: string) => {
    // TODO: Implement classroom edit logic
    console.log("Editing classroom:", classroomId);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <Heading
          title="Classrooms"
          description="Manage your classrooms and student enrollments"
        />
        <ClassroomCreationDialog
          open={isCreateDialogOpen}
          onOpenChange={setIsCreateDialogOpen}
        />
      </div>

      {/* Stats */}
      <ClassroomStats
        classroomCount={
          isPending ? "..." : filteredClassrooms.length.toString()
        }
        studentCount={
          isPending
            ? "..."
            : filteredClassrooms
                .reduce((acc, c) => acc + (c.studentsCount || 0), 0)
                .toString()
        }
        examCount={
          isPending
            ? "..."
            : filteredClassrooms
                .reduce((acc, c) => acc + (c.examsCount || 0), 0)
                .toString()
        }
      />

      {/* Separator */}
      <div className="space-y-4">
        <div className="flex items-center gap-4">
          <h2 className="text-xl font-semibold">
            All Classrooms
            {hasActiveFilters && (
              <span className="text-sm font-normal text-muted-foreground ml-2">
                ({filteredClassrooms.length} result
                {filteredClassrooms.length !== 1 ? "s" : ""})
              </span>
            )}
          </h2>
          <Separator className="flex-1" />
        </div>
      </div>

      {/* Filters */}
      <ClassroomFilters
        searchQuery={searchQuery}
        selectedMajor={selectedMajor}
        selectedYear={selectedYear}
        majorOptions={majorOptions}
        academicYears={academicYears}
        hasActiveFilters={hasActiveFilters}
        onSearchChange={setSearchQuery}
        onMajorChange={setSelectedMajor}
        onYearChange={setSelectedYear}
        onClearFilters={clearFilters}
      />

      {/* Classrooms Grid */}
      {error ? (
        <div className="flex flex-col items-center justify-center gap-4 py-12">
          <p className="text-destructive">Error loading classrooms</p>
          <p className="text-sm text-muted-foreground">
            {error instanceof Error ? error.message : "Unknown error"}
          </p>
        </div>
      ) : isPending ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-48 w-full" />
          ))}
        </div>
      ) : filteredClassrooms.length === 0 ? (
        <ClassroomEmptyState
          hasActiveFilters={hasActiveFilters}
          onClearFilters={clearFilters}
          onCreateClassroom={() => setIsCreateDialogOpen(true)}
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {filteredClassrooms.map((classroom) => (
            <ClassroomCard
              key={classroom.id}
              classroom={classroom}
              majorOptions={majorOptions}
              onEdit={handleEditClassroom}
              onDelete={handleDeleteClassroom}
            />
          ))}
        </div>
      )}
    </div>
  );
}
