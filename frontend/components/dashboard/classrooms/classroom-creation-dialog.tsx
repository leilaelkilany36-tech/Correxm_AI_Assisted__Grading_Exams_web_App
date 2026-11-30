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
import { Textarea } from "@/components/ui/textarea";
import { Major } from "@prisma-client/enums";
import {
  Select,
  SelectItem,
  SelectContent,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Combobox,
  ComboboxContent,
  ComboboxEmpty,
  ComboboxInput,
  ComboboxItem,
  ComboboxList,
} from "@/components/ui/combobox";
import {
  Item,
  ItemContent,
  ItemDescription,
  ItemMedia,
  ItemTitle,
} from "@/components/ui/item";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import api from "@/lib/api-client";
import { authClient } from "@/lib/auth-client";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Spinner } from "@/components/ui/spinner";
import { toast } from "sonner";

const formSchema = z.object({
  name: z
    .string()
    .min(3, "Classroom name must be at least 3 characters.")
    .max(100, "Classroom name must be at most 100 characters."),
  description: z
    .string()
    .max(500, "Description must be at most 500 characters.")
    .optional(),
  major: z.enum(Major).optional().default(Major.IL),
  academicYear: z
    .string()
    .min(9, "Academic year must be at least 9 characters.")
    .default("2025-2026"),
  instructorId: z.string().optional(),
});

type FormData = z.infer<typeof formSchema>;

interface ClassroomCreationDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function ClassroomCreationDialog({
  open,
  onOpenChange,
}: ClassroomCreationDialogProps) {
  const queryClient = useQueryClient();
  const { data: session } = authClient.useSession();
  const isAdmin = session?.user?.role === "admin";

  const { data: teachers, isPending: isTeachersPending } = useQuery({
    queryKey: ["teachers"],
    queryFn: async () => {
      const teachers = await api.users.getTeachers();
      return teachers.data;
    },
    enabled: isAdmin,
  });
  const isLoadingTeachers = isAdmin && isTeachersPending;

  const form = useForm({
    resolver: zodResolver(formSchema),
    defaultValues: {
      name: "",
      description: "",
      major: Major.IL,
      academicYear: "2025-2026",
      instructorId: undefined,
    },
  });

  const { mutateAsync: createClassroom, isPending } = useMutation({
    mutationKey: ["createClassroom"],
    mutationFn: async (classroomData: FormData & { instructorId: string }) => {
      const classroom = await api.classrooms.create({
        name: classroomData.name,
        description: classroomData.description,
        major: classroomData.major,
        academic_year: classroomData.academicYear,
        instructor_id: classroomData.instructorId,
      });
      return classroom.data;
    },
    onSuccess(data) {
      queryClient.invalidateQueries({ queryKey: ["classrooms"] });
      onOpenChange(false);
      form.reset();
      console.log("Created classroom:", data);
      toast.success("Classroom created successfully!");
    },
  });

  const handleSubmit = async (data: FormData) => {
    const instructorId = isAdmin ? data.instructorId : session?.user?.id;
    if (!instructorId) {
      if (isAdmin) {
        form.setError("instructorId", {
          type: "required",
          message: "Select the teacher responsible for this classroom.",
        });
      } else {
        toast.error("Sign in with a teacher or administrator account to create a classroom.");
      }
      return;
    }
    await createClassroom({ ...data, instructorId });
  };

  const handleCancel = () => {
    form.reset();
    onOpenChange(false);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogTrigger render={<Button className={"gap-2"} />}>
        <Plus className="h-4 w-4" />
        Create Classroom
      </DialogTrigger>
      <DialogContent className="sm:max-w-125 overflow-y-auto max-h-[90vh]">
        <form
          id="classroom-creation-form"
          onSubmit={form.handleSubmit(handleSubmit)}
        >
          <DialogHeader>
            <DialogTitle>Create New Classroom</DialogTitle>
            <DialogDescription>
              {isAdmin
                ? "Add a classroom and choose the teacher responsible for it."
                : "Add a classroom to organize your students and exams."}
            </DialogDescription>
          </DialogHeader>
          <FieldSet disabled={isLoadingTeachers} className="py-4">
            <FieldGroup aria-disabled={isLoadingTeachers}>
              <Controller
                name="name"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="classroom-name">
                      Classroom Name
                    </FieldLabel>
                    <Input
                      {...field}
                      id="classroom-name"
                      aria-invalid={fieldState.invalid}
                      placeholder="e.g., Mathematics 101"
                      autoComplete="off"
                    />
                    <FieldDescription>
                      Choose a descriptive name for your classroom.
                    </FieldDescription>
                    {fieldState.invalid && (
                      <FieldError errors={[fieldState.error]} />
                    )}
                  </Field>
                )}
              />
              {isAdmin && (
                <Controller
                  name="instructorId"
                  control={form.control}
                  render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="classroom-instructor">
                      Instructor
                    </FieldLabel>
                    <Combobox
                      items={teachers || []}
                      value={
                        teachers?.find((t) => t.id === field.value) || null
                      }
                      onValueChange={(teacher) => {
                        field.onChange(teacher?.id || "");
                      }}
                      itemToStringLabel={(teacher) => teacher?.name || ""}
                    >
                      <ComboboxInput placeholder="Search teachers..." />
                      <ComboboxContent>
                        <ComboboxEmpty>No Teachers found.</ComboboxEmpty>
                        <ComboboxList>
                          {(teacher) => (
                            <ComboboxItem key={teacher.id} value={teacher}>
                              <Item size="xs" className="p-0">
                                <ItemMedia>
                                  <Avatar>
                                    <AvatarImage
                                      src={teacher?.image || ""}
                                      alt={teacher?.name || ""}
                                    />
                                    <AvatarFallback>
                                      {teacher?.name.charAt(0) || ""}
                                    </AvatarFallback>
                                  </Avatar>
                                </ItemMedia>
                                <ItemContent>
                                  <ItemTitle>
                                    {teacher?.name || "User"}
                                  </ItemTitle>
                                  <ItemDescription>
                                    {teacher?.email || ""}
                                  </ItemDescription>
                                </ItemContent>
                              </Item>
                            </ComboboxItem>
                          )}
                        </ComboboxList>
                      </ComboboxContent>
                    </Combobox>
                    <FieldDescription>
                      Select the teacher who will lead this classroom.
                    </FieldDescription>
                    {fieldState.invalid && (
                      <FieldError errors={[fieldState.error]} />
                    )}
                  </Field>
                  )}
                />
              )}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <Controller
                  name="academicYear"
                  control={form.control}
                  render={({ field, fieldState }) => (
                    <Field data-invalid={fieldState.invalid}>
                      <FieldLabel htmlFor="classroom-academic-year">
                        Academic Year
                      </FieldLabel>
                      <Input
                        {...field}
                        id="classroom-academic-year"
                        aria-invalid={fieldState.invalid}
                        placeholder="e.g., 2025-2026"
                      />
                      <FieldDescription>
                        The academic year of the classroom.
                      </FieldDescription>
                      {fieldState.invalid && (
                        <FieldError errors={[fieldState.error]} />
                      )}
                    </Field>
                  )}
                />
                <Controller
                  name="major"
                  control={form.control}
                  render={({ field, fieldState }) => (
                    <Field data-invalid={fieldState.invalid}>
                      <FieldLabel htmlFor="classroom-major">Major</FieldLabel>
                      <Select
                        value={field.value || Major.IL}
                        onValueChange={field.onChange}
                        id="classroom-major"
                        aria-invalid={fieldState.invalid}
                      >
                        <SelectTrigger>
                          <SelectValue
                            render={(props, state) => (
                              <span {...props}>
                                {Major[state.value as keyof typeof Major]}
                              </span>
                            )}
                          />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value={Major.IL}>IL</SelectItem>
                          <SelectItem value={Major.SDBDIA}>SDBDIA</SelectItem>
                          <SelectItem value={Major.SITCN}>SITCN</SelectItem>
                          <SelectItem value={Major.MGSI}>MGSI</SelectItem>
                        </SelectContent>
                      </Select>
                      <FieldDescription>
                        The major of the classroom.
                      </FieldDescription>
                      {fieldState.invalid && (
                        <FieldError errors={[fieldState.error]} />
                      )}
                    </Field>
                  )}
                />
              </div>
              <Controller
                name="description"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="classroom-description">
                      Description
                    </FieldLabel>
                    <Textarea
                      {...field}
                      id="classroom-description"
                      aria-invalid={fieldState.invalid}
                      placeholder="Brief description of the classroom..."
                      rows={3}
                      className="resize-none"
                    />
                    <FieldDescription>
                      Optional: Add details about the classroom subject or
                      purpose.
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
              form="classroom-creation-form"
              disabled={isPending}
            >
              {isPending ? (
                <>
                  <Spinner />
                  Creating...
                </>
              ) : (
                "Create Classroom"
              )}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
