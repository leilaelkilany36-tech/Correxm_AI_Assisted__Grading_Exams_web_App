"use client";

import { useState, useMemo } from "react";
import { Card, CardContent } from "@/components/ui/card";
import { useQuery } from "@tanstack/react-query";
import api from "@/lib/api-client";
import { Spinner } from "@/components/ui/spinner";
import { Heading } from "@/components/ui/page-header";
import { Separator } from "@/components/ui/separator";
import { UserStats } from "@/components/dashboard/users/user-stats";
import { UserFilters } from "@/components/dashboard/users/user-filters";
import { UserTable } from "@/components/dashboard/users/user-table";
import { UserEmptyState } from "@/components/dashboard/users/user-empty-state";

export default function UsersPage() {
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedRole, setSelectedRole] = useState("all");
  const [dialogOpen, setDialogOpen] = useState(false);

  const {
    data: usersResponse,
    isLoading,
  } = useQuery({
    queryKey: ["users"],
    queryFn: async () => {
      const response = await api.users.getAll();
      return response;
    },
  });

  const users = usersResponse?.data ?? [];

  const filteredUsers = useMemo(() => {
    return users.filter((user) => {
      const matchesSearch =
        user.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        user.email.toLowerCase().includes(searchQuery.toLowerCase());
      const matchesRole = selectedRole === "all" || user.role === selectedRole;
      return matchesSearch && matchesRole;
    });
  }, [users, searchQuery, selectedRole]);

  const hasActiveFilters = searchQuery !== "" || selectedRole !== "all";

  const clearFilters = () => {
    setSearchQuery("");
    setSelectedRole("all");
  };

  const getRoleBadgeVariant = (
    role: string,
  ): "purple" | "warning" | "success" | "secondary" => {
    switch (role) {
      case "admin":
        return "purple";
      case "teacher":
        return "warning";
      case "student":
        return "success";
      default:
        return "secondary";
    }
  };

  const stats = useMemo(() => {
    return {
      total: users.length,
      admins: users.filter((u) => u.role === "admin").length,
      teachers: users.filter((u) => u.role === "teacher").length,
      students: users.filter((u) => u.role === "student").length,
    };
  }, [users]);

  return (
    <div className="space-y-6">
      <Heading
        title="User Management"
        description="Manage users, roles, and permissions"
      />

      <UserStats
        totalUsers={isLoading ? "..." : stats.total}
        adminCount={isLoading ? "..." : stats.admins}
        teacherCount={isLoading ? "..." : stats.teachers}
        studentCount={isLoading ? "..." : stats.students}
      />

      <div className="space-y-4">
        <div className="flex items-center gap-4">
          <h2 className="text-xl font-semibold">
            All Users
            {hasActiveFilters && (
              <span className="text-sm font-normal text-muted-foreground ml-2">
                ({filteredUsers.length} result
                {filteredUsers.length !== 1 ? "s" : ""})
              </span>
            )}
          </h2>
          <Separator className="flex-1" />
        </div>
      </div>

      <UserFilters
        searchQuery={searchQuery}
        selectedRole={selectedRole}
        hasActiveFilters={hasActiveFilters}
        onSearchChange={setSearchQuery}
        onRoleChange={setSelectedRole}
        onClearFilters={clearFilters}
        dialogOpen={dialogOpen}
        onDialogOpenChange={setDialogOpen}
      />

      <Card className="p-0">
        <CardContent className="p-0">
          {isLoading ? (
            <div className="flex items-center justify-center py-12">
              <div className="text-center">
                <Spinner className="mx-auto mb-4" />
                <p className="text-sm text-muted-foreground">
                  Loading users...
                </p>
              </div>
            </div>
          ) : filteredUsers.length === 0 ? (
            <UserEmptyState
              hasActiveFilters={hasActiveFilters}
              onClearFilters={clearFilters}
              onCreateUser={() => setDialogOpen(true)}
            />
          ) : (
            <UserTable
              users={filteredUsers}
              getRoleBadgeVariant={getRoleBadgeVariant}
            />
          )}
        </CardContent>
      </Card>

      {!isLoading && filteredUsers.length > 0 && (
        <div className="flex items-center justify-between text-sm text-muted-foreground">
          <p>
            Showing {filteredUsers.length} of {users.length} users
          </p>
        </div>
      )}
    </div>
  );
}
