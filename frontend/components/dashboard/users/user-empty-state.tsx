import { Button } from "@/components/ui/button";
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { Users, Plus, SearchX } from "lucide-react";

interface UserEmptyStateProps {
  hasActiveFilters: boolean;
  onClearFilters: () => void;
  onCreateUser: () => void;
}

export function UserEmptyState({
  hasActiveFilters,
  onClearFilters,
  onCreateUser,
}: UserEmptyStateProps) {
  return (
    <Empty className="border">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          {hasActiveFilters ? (
            <SearchX className="size-6" />
          ) : (
            <Users className="size-6" />
          )}
        </EmptyMedia>
        <EmptyTitle>
          {hasActiveFilters ? "No users found" : "No users yet"}
        </EmptyTitle>
        <EmptyDescription>
          {hasActiveFilters
            ? "Try adjusting your filters to see more results."
            : "Get started by creating your first user to manage the system."}
        </EmptyDescription>
      </EmptyHeader>
      <EmptyContent>
        {hasActiveFilters ? (
          <Button variant="outline" onClick={onClearFilters}>
            Clear Filters
          </Button>
        ) : (
          <Button onClick={onCreateUser}>
            <Plus className="h-4 w-4 mr-2" />
            Create Your First User
          </Button>
        )}
      </EmptyContent>
    </Empty>
  );
}
