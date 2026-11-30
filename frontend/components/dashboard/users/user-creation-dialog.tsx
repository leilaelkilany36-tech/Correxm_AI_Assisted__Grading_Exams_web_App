"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Plus } from "lucide-react";
import { Controller, useForm } from "react-hook-form";
import * as z from "zod";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  Field,
  FieldDescription,
  FieldError,
  FieldGroup,
  FieldLabel,
  FieldSet,
} from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import api from "@/lib/api-client";
import { Spinner } from "@/components/ui/spinner";
import { toast } from "sonner";
import type { AxiosError } from "axios";

const formSchema = z.object({
  name: z
    .string()
    .min(2, "Name must be at least 2 characters.")
    .max(100, "Name must be at most 100 characters."),
  email: z
    .string()
    .email("Invalid email address.")
    .max(255, "Email must be at most 255 characters."),
  password: z
    .string()
    .min(8, "Password must be at least 8 characters.")
    .max(100, "Password must be at most 100 characters."),
  role: z.enum(["student", "teacher", "admin"]).default("student"),
});

type FormData = z.infer<typeof formSchema>;

const ROLES = [
  { value: "student", label: "Student" },
  { value: "teacher", label: "Teacher" },
  { value: "admin", label: "Admin" },
];

interface UserCreationDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function UserCreationDialog({
  open,
  onOpenChange,
}: UserCreationDialogProps) {
  const queryClient = useQueryClient();

  const form = useForm({
    resolver: zodResolver(formSchema),
    defaultValues: {
      name: "",
      email: "",
      password: "",
      role: "student",
    },
  });

  const { mutateAsync: createUser, isPending } = useMutation({
    mutationKey: ["createUser"],
    mutationFn: async (userData: FormData) => {
      const user = await api.users.create({
        name: userData.name,
        email: userData.email,
        password: userData.password,
        role: userData.role,
      });
      return user.data;
    },
    onSuccess(data) {
      queryClient.invalidateQueries({ queryKey: ["users"] });
      onOpenChange(false);
      form.reset();
      console.log("Created user:", data);
      toast.success("User created successfully!");
    },
    onError(error: AxiosError<{ error?: string }>) {
      const errorMessage =
        error.response?.data?.error || "Failed to create user";
      toast.error(errorMessage);
    },
  });

  const handleSubmit = async (data: FormData) => {
    await createUser(data);
  };

  const handleCancel = () => {
    form.reset();
    onOpenChange(false);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogTrigger render={<Button className={"gap-2"} />}>
        <Plus className="h-4 w-4" />
        Create User
      </DialogTrigger>
      <DialogContent className="sm:max-w-125 overflow-y-auto max-h-[90vh]">
        <form
          id="user-creation-form"
          onSubmit={form.handleSubmit(handleSubmit)}
        >
          <DialogHeader>
            <DialogTitle>Create New User</DialogTitle>
            <DialogDescription>
              Add a new user to the system with their credentials and role.
            </DialogDescription>
          </DialogHeader>
          <FieldSet className="py-4">
            <FieldGroup>
              <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
                <Controller
                  name="name"
                  control={form.control}
                  render={({ field, fieldState }) => (
                    <Field data-invalid={fieldState.invalid}>
                      <FieldLabel htmlFor="user-name">Name</FieldLabel>
                      <Input
                        {...field}
                        id="user-name"
                        aria-invalid={fieldState.invalid}
                        placeholder="e.g., John Doe"
                        autoComplete="name"
                      />
                      <FieldDescription>
                        Enter the full name of the user.
                      </FieldDescription>
                      {fieldState.invalid && (
                        <FieldError errors={[fieldState.error]} />
                      )}
                    </Field>
                  )}
                />
                <Controller
                  name="role"
                  control={form.control}
                  render={({ field, fieldState }) => (
                    <Field data-invalid={fieldState.invalid}>
                      <FieldLabel htmlFor="user-role">Role</FieldLabel>
                      <Select
                        value={field.value}
                        onValueChange={field.onChange}
                        items={ROLES}
                      >
                        <SelectTrigger
                          id="user-role"
                          aria-invalid={fieldState.invalid}
                        >
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectGroup>
                            {ROLES.map((item) => (
                              <SelectItem key={item.value} value={item.value}>
                                {item.label}
                              </SelectItem>
                            ))}
                          </SelectGroup>
                        </SelectContent>
                      </Select>
                      <FieldDescription>
                        Assign a role to the user.
                      </FieldDescription>
                      {fieldState.invalid && (
                        <FieldError errors={[fieldState.error]} />
                      )}
                    </Field>
                  )}
                />
              </div>
              <Controller
                name="email"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="user-email">Email</FieldLabel>
                    <Input
                      {...field}
                      id="user-email"
                      type="email"
                      aria-invalid={fieldState.invalid}
                      placeholder="e.g., john@example.com"
                      autoComplete="email"
                    />
                    <FieldDescription>
                      This will be used as the user&apos;s login email.
                    </FieldDescription>
                    {fieldState.invalid && (
                      <FieldError errors={[fieldState.error]} />
                    )}
                  </Field>
                )}
              />
              <Controller
                name="password"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="user-password">Password</FieldLabel>
                    <Input
                      {...field}
                      id="user-password"
                      type="password"
                      aria-invalid={fieldState.invalid}
                      placeholder="Minimum 8 characters"
                      autoComplete="new-password"
                    />
                    <FieldDescription>
                      Create a secure password for the user.
                    </FieldDescription>
                    {fieldState.invalid && (
                      <FieldError errors={[fieldState.error]} />
                    )}
                  </Field>
                )}
              />
            </FieldGroup>
          </FieldSet>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={handleCancel}>
              Cancel
            </Button>
            <Button
              type="submit"
              form="user-creation-form"
              disabled={isPending}
            >
              {isPending ? (
                <>
                  <Spinner />
                  Creating...
                </>
              ) : (
                "Create User"
              )}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
