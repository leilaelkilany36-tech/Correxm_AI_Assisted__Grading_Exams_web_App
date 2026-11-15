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

interface ClassroomFiltersProps {
  searchQuery: string;
  selectedMajor: string;
  selectedYear: string;
  majorOptions: Array<{ value: string; label: string }>;
  academicYears: string[];
  hasActiveFilters: boolean;
  onSearchChange: (value: string) => void;
  onMajorChange: (value: string) => void;
  onYearChange: (value: string) => void;
  onClearFilters: () => void;
}

export function ClassroomFilters({
  searchQuery,
  selectedMajor,
  selectedYear,
  majorOptions,
  academicYears,
  hasActiveFilters,
  onSearchChange,
  onMajorChange,
  onYearChange,
  onClearFilters,
}: ClassroomFiltersProps) {
  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-col sm:flex-row gap-4">
        {/* Search Input */}
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search classrooms..."
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            className="pl-9"
          />
        </div>

        {/* Major Filter */}
        <Select
          value={selectedMajor}
          onValueChange={(value) => onMajorChange(value || "all")}
        >
          <SelectTrigger className="w-full sm:w-45">
            <SelectValue>
              {selectedMajor === "all" ? "All Majors" : selectedMajor}
            </SelectValue>
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Majors</SelectItem>
            {majorOptions.map((major) => (
              <SelectItem key={major.value} value={major.value}>
                {major.value}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        {/* Academic Year Filter */}
        <Select
          value={selectedYear}
          onValueChange={(value) => onYearChange(value || "all")}
        >
          <SelectTrigger className="w-full sm:w-50">
            <SelectValue>
              {selectedYear === "all" ? "All Years" : selectedYear}
            </SelectValue>
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Years</SelectItem>
            {academicYears.map((year) => (
              <SelectItem key={year} value={year}>
                {year}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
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
          {selectedMajor !== "all" && (
            <Badge variant="secondary" className="gap-1">
              Major: {selectedMajor}
              <X
                className="h-3 w-3 cursor-pointer"
                onClick={() => onMajorChange("all")}
              />
            </Badge>
          )}
          {selectedYear !== "all" && (
            <Badge variant="secondary" className="gap-1">
              Year: {selectedYear}
              <X
                className="h-3 w-3 cursor-pointer"
                onClick={() => onYearChange("all")}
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
