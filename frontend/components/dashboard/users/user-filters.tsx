import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Search, X } from "lucide-react";
import { UserCreationDialog } from "./user-creation-dialog";
import { UserImportDialog } from "./user-import-dialog";

interface UserFiltersProps {
  searchQuery: string;
  selectedRole: string;
  hasActiveFilters: boolean;
  onSearchChange: (value: string) => void;
  onRoleChange: (value: string) => void;
  onClearFilters: () => void;
  dialogOpen: boolean;
  onDialogOpenChange: (open: boolean) => void;
}

export function UserFilters({
  searchQuery,
  selectedRole,
  hasActiveFilters,
  onSearchChange,
  onRoleChange,
  onClearFilters,
  dialogOpen,
  onDialogOpenChange,
}: UserFiltersProps) {
  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-col sm:flex-row gap-4">
        {/* Search Input */}
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search users by name or email..."
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            className="pl-9"
          />
        </div>

        {/* Role Filter */}
        <Select
          value={selectedRole}
          onValueChange={(value) => onRoleChange(value || "all")}
        >
          <SelectTrigger className="w-full sm:w-45">
            <SelectValue>
              {selectedRole === "all"
                ? "All Roles"
                : selectedRole.charAt(0).toUpperCase() + selectedRole.slice(1)}
            </SelectValue>
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Roles</SelectItem>
            <SelectItem value="student">Student</SelectItem>
            <SelectItem value="teacher">Teacher</SelectItem>
            <SelectItem value="admin">Admin</SelectItem>
          </SelectContent>
        </Select>

        <div className="flex items-center gap-2">
          <UserImportDialog />
          <UserCreationDialog open={dialogOpen} onOpenChange={onDialogOpenChange} />
        </div>
      </div>

      {/* Active Filters Display */}
      {hasActiveFilters && (
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-sm text-muted-foreground">Active filters:</span>
          {searchQuery && (
            <Badge variant="secondary" className="gap-1">
              Search: {searchQuery}
              <X
                className="h-3 w-3 cursor-pointer"
                onClick={() => onSearchChange("")}
              />
            </Badge>
          )}
          {selectedRole !== "all" && (
            <Badge variant="secondary" className="gap-1">
              Role: {selectedRole.charAt(0).toUpperCase() + selectedRole.slice(1)}
              <X
                className="h-3 w-3 cursor-pointer"
                onClick={() => onRoleChange("all")}
              />
            </Badge>
          )}
          <Button
            variant="ghost"
            size="sm"
            onClick={onClearFilters}
            className="h-6 text-xs"
          >
            Clear all
          </Button>
        </div>
      )}
    </div>
  );
}
