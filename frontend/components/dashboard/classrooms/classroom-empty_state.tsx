import { Button } from "@/components/ui/button";
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { BookOpen, Plus, SearchX } from "lucide-react";

interface ClassroomEmptyStateProps {
  hasActiveFilters: boolean;
  onClearFilters: () => void;
  onCreateClassroom: () => void;
}

export function ClassroomEmptyState({
  hasActiveFilters,
  onClearFilters,
  onCreateClassroom,
}: ClassroomEmptyStateProps) {
  return (
    <Empty className="border">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          {hasActiveFilters ? (
            <SearchX className="size-6" />
          ) : (
            <BookOpen className="size-6" />
          )}
        </EmptyMedia>
        <EmptyTitle>
          {hasActiveFilters ? "No classrooms found" : "No classrooms yet"}
        </EmptyTitle>
        <EmptyDescription>
          {hasActiveFilters
            ? "Try adjusting your filters to see more results."
            : "Get started by creating your first classroom to organize students and exams."}
        </EmptyDescription>
      </EmptyHeader>
      <EmptyContent>
        {hasActiveFilters ? (
          <Button variant="outline" onClick={onClearFilters}>
            Clear Filters
          </Button>
        ) : (
          <Button onClick={onCreateClassroom}>
            <Plus className="h-4 w-4 mr-2" />
            Create Your First Classroom
          </Button>
        )}
      </EmptyContent>
    </Empty>
  );
}
