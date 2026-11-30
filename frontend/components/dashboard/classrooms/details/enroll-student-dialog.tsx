"use client";

import { useState } from "react";
import { useForm, Controller } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { UserPlus } from "lucide-react";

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
  FieldError,
  FieldGroup,
  FieldLabel,
  FieldSet,
} from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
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
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import api from "@/lib/api-client";
import { AxiosError } from "axios";

const existingStudentSchema = z.object({
  studentId: z.string().min(1, "Please select a student"),
  examNumber: z.coerce
    .number({ message: "Exam number is required" })
    .min(1, "Exam number is required"),
});

const newStudentSchema = z.object({
  name: z.string().min(2, "Name must be at least 2 characters"),
  email: z.string().email("Invalid email address"),
  examNumber: z.coerce
    .number({ message: "Exam number is required" })
    .min(1, "Exam number is required"),
});

interface EnrollStudentDialogProps {
  classroomId: string;
}

export function EnrollStudentDialog({ classroomId }: EnrollStudentDialogProps) {
  const [open, setOpen] = useState(false);
  const [activeTab, setActiveTab] = useState("existing");
  const queryClient = useQueryClient();

  const { data: studentsResponse, isLoading: isLoadingStudents } = useQuery({
    queryKey: ["all-students"],
    queryFn: () => api.users.getStudents({ limit: 1000 }),
    enabled: open && activeTab === "existing",
  });

  const students = studentsResponse?.data || [];

  const existingForm = useForm({
    resolver: zodResolver(existingStudentSchema),
    defaultValues: {
      studentId: "",
    },
  });

  const newForm = useForm({
    resolver: zodResolver(newStudentSchema),
    defaultValues: {
      name: "",
      email: "",
    },
  });

  const { mutateAsync: enrollStudent, isPending } = useMutation({
    mutationFn: (data: Parameters<typeof api.classrooms.enrollStudent>[1]) =>
      api.classrooms.enrollStudent(classroomId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["classroom-students", classroomId],
      });
      toast.success("Student enrolled successfully");
      setOpen(false);
      existingForm.reset();
      newForm.reset();
    },
    onError: (error: AxiosError<{ error: string }>) => {
      toast.error(error.response?.data?.error || "Failed to enroll student");
    },
  });

  const onExistingSubmit = async (
    data: z.infer<typeof existingStudentSchema>,
  ) => {
    await enrollStudent({
      student_id: data.studentId,
      exam_number: data.examNumber,
    });
  };

  const onNewSubmit = async (data: z.infer<typeof newStudentSchema>) => {
    await enrollStudent({
      name: data.name,
      email: data.email,
      exam_number: data.examNumber,
    });
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={<Button />}>
        <UserPlus className="h-4 w-4" />
        Enroll Student
      </DialogTrigger>
      <DialogContent className="sm:max-w-120">
        <DialogHeader>
          <DialogTitle>Enroll Student</DialogTitle>
          <DialogDescription>
            Add a student to this classroom by selecting an existing user or
            creating a new one.
          </DialogDescription>
        </DialogHeader>

        <Tabs value={activeTab} onValueChange={setActiveTab} className="mt-4">
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="existing">Existing Student</TabsTrigger>
            <TabsTrigger value="new">New Student</TabsTrigger>
          </TabsList>

          <TabsContent value="existing" className="mt-4">
            <form
              onSubmit={existingForm.handleSubmit(onExistingSubmit)}
              className="space-y-4"
            >
              <FieldSet disabled={isPending}>
                <FieldGroup>
                  <Controller
                    name="studentId"
                    control={existingForm.control}
                    render={({ field, fieldState }) => (
                      <Field data-invalid={fieldState.invalid}>
                        <FieldLabel>Select Student</FieldLabel>
                        <Combobox
                          items={students}
                          value={
                            students.find((s) => s.id === field.value) || null
                          }
                          onValueChange={(student) => {
                            field.onChange(student?.id || "");
                          }}
                          itemToStringLabel={(student) => student?.name || ""}
                        >
                          <ComboboxInput placeholder="Search students..." />
                          <ComboboxContent>
                            <ComboboxEmpty>No students found.</ComboboxEmpty>
                            <ComboboxList>
                              {(student) => (
                                <ComboboxItem key={student.id} value={student}>
                                  <Item size="xs" className="p-0">
                                    <ItemMedia>
                                      <Avatar>
                                        <AvatarImage
                                          src={student?.image || ""}
                                          alt={student?.name || ""}
                                        />
                                        <AvatarFallback>
                                          {student?.name.charAt(0) || ""}
                                        </AvatarFallback>
                                      </Avatar>
                                    </ItemMedia>
                                    <ItemContent>
                                      <ItemTitle>
                                        {student?.name || "User"}
                                      </ItemTitle>
                                      <ItemDescription>
                                        {student?.email || ""}
                                      </ItemDescription>
                                    </ItemContent>
                                  </Item>
                                </ComboboxItem>
                              )}
                            </ComboboxList>
                          </ComboboxContent>
                        </Combobox>
                        {fieldState.invalid && (
                          <FieldError errors={[fieldState.error]} />
                        )}
                      </Field>
                    )}
                  />

                  <Controller
                    name="examNumber"
                    control={existingForm.control}
                    render={({ field, fieldState }) => (
                      <Field data-invalid={fieldState.invalid}>
                        <FieldLabel>Exam Number</FieldLabel>
                        <Input
                          type="number"
                          placeholder="e.g., 37"
                          {...field}
                          value={String(field.value ?? "")}
                        />
                        {fieldState.invalid && (
                          <FieldError errors={[fieldState.error]} />
                        )}
                      </Field>
                    )}
                  />
                </FieldGroup>
              </FieldSet>
              <DialogFooter>
                <Button type="submit" disabled={isPending} className="w-full">
                  {isPending ? "Enrolling..." : "Enroll Student"}
                </Button>
              </DialogFooter>
            </form>
          </TabsContent>

          <TabsContent value="new" className="mt-4">
            <form
              onSubmit={newForm.handleSubmit(onNewSubmit)}
              className="space-y-4"
            >
              <FieldSet disabled={isPending}>
                <FieldGroup>
                  <Controller
                    name="name"
                    control={newForm.control}
                    render={({ field, fieldState }) => (
                      <Field data-invalid={fieldState.invalid}>
                        <FieldLabel>Full Name</FieldLabel>
                        <Input {...field} placeholder="Mohamed EL GUARIR" />
                        {fieldState.invalid && (
                          <FieldError errors={[fieldState.error]} />
                        )}
                      </Field>
                    )}
                  />

                  <Controller
                    name="email"
                    control={newForm.control}
                    render={({ field, fieldState }) => (
                      <Field data-invalid={fieldState.invalid}>
                        <FieldLabel>Email Address</FieldLabel>
                        <Input
                          {...field}
                          type="email"
                          placeholder="mohamed.elguarir@example.com"
                        />
                        {fieldState.invalid && (
                          <FieldError errors={[fieldState.error]} />
                        )}
                      </Field>
                    )}
                  />

                  <Controller
                    name="examNumber"
                    control={newForm.control}
                    render={({ field, fieldState }) => (
                      <Field data-invalid={fieldState.invalid}>
                        <FieldLabel>Exam Number</FieldLabel>
                        <Input
                          {...field}
                          value={String(field.value ?? "")}
                          type="number"
                          placeholder="e.g., 37"
                        />
                        {fieldState.invalid && (
                          <FieldError errors={[fieldState.error]} />
                        )}
                      </Field>
                    )}
                  />

                  <div className="bg-muted/50 p-3 rounded-md text-xs text-muted-foreground">
                    <p className="font-medium mb-1">Note:</p>
                    <p>
                      New students will be created with a default password:{" "}
                      <strong>ENSIASD{new Date().getFullYear()}</strong>
                    </p>
                  </div>
                </FieldGroup>
              </FieldSet>
              <DialogFooter>
                <Button type="submit" disabled={isPending} className="w-full">
                  {isPending ? "Enrolling..." : "Create & Enroll Student"}
                </Button>
              </DialogFooter>
            </form>
          </TabsContent>
        </Tabs>
      </DialogContent>
    </Dialog>
  );
}
