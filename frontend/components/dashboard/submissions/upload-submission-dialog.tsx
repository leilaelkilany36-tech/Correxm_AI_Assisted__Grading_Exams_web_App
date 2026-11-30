"use client";

import { useState } from "react";
import { useForm, Controller } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Upload, FileText, Loader2, X } from "lucide-react";
import { toast } from "sonner";
import { AxiosError } from "axios";

import { api } from "@/lib/api-client";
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

const formSchema = z.object({
  studentId: z.string().min(1, "Please select a student"),
});

type FormData = z.infer<typeof formSchema>;

interface UploadSubmissionDialogProps {
  examId: string;
  classroomId: string;
}

export function UploadSubmissionDialog({
  examId,
  classroomId,
}: UploadSubmissionDialogProps) {
  const [open, setOpen] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const queryClient = useQueryClient();

  const form = useForm({
    resolver: zodResolver(formSchema),
    defaultValues: {
      studentId: "",
    },
  });

  // Fetch classroom students
  const { data: studentsResponse, isLoading: isLoadingStudents } = useQuery({
    queryKey: ["classroom-students", classroomId],
    queryFn: () => api.classrooms.getStudents(classroomId),
    enabled: open,
  });

  const students = studentsResponse?.data || [];

  // Upload mutation
  const { mutateAsync: uploadSubmission, isPending } = useMutation({
    mutationFn: (data: FormData) =>
      api.submissions.upload({
        examId,
        studentId: data.studentId,
        file: file!,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["exam-submissions", examId] });
      toast.success("Submission uploaded successfully", {
        description:
          "The submission is being processed. This may take a few moments.",
      });
      setOpen(false);
      form.reset();
      setFile(null);
    },
    onError: (error: AxiosError<{ error?: string; detail?: string }>) => {
      toast.error("Failed to upload submission", {
        description:
          error.response?.data?.detail ||
          error.response?.data?.error ||
          "Please try again later.",
      });
    },
  });

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile) {
      // Validate file type
      if (selectedFile.type !== "application/pdf") {
        toast.error("Invalid file type", {
          description: "Please upload a PDF file",
        });
        return;
      }

      // Validate file size (max 10MB)
      if (selectedFile.size > 10 * 1024 * 1024) {
        toast.error("File too large", {
          description: "Please upload a file smaller than 10MB",
        });
        return;
      }

      setFile(selectedFile);
    }
  };

  const onSubmit = async (data: FormData) => {
    if (!file) {
      toast.error("Please select a file");
      return;
    }

    await uploadSubmission(data);
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={<Button className="gap-2" />}>
        <Upload className="h-4 w-4" />
        Upload Submission
      </DialogTrigger>
      <DialogContent className="sm:max-w-120 overflow-y-auto max-h-[90vh]">
        <form onSubmit={form.handleSubmit(onSubmit)}>
          <DialogHeader>
            <DialogTitle>Upload Student Submission</DialogTitle>
            <DialogDescription>
              Upload a scanned exam sheet for automatic grading and processing.
            </DialogDescription>
          </DialogHeader>

          <FieldSet className="py-4" disabled={isPending}>
            <FieldGroup>
              {/* Student Selection */}
              <Controller
                name="studentId"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel>Select Student</FieldLabel>
                    <Combobox
                      items={students}
                      value={students.find((s) => s.id === field.value) || null}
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

              {/* File Upload */}
              <Field>
                <FieldLabel>Exam Sheet (PDF)</FieldLabel>
                <div
                  className={`relative flex flex-col items-center justify-center rounded-lg border-2 border-dashed p-4 transition-colors ${
                    file
                      ? "border-primary bg-primary/5"
                      : "border-muted-foreground/25 hover:border-primary/50"
                  }`}
                >
                  <input
                    type="file"
                    accept=".pdf"
                    onChange={handleFileChange}
                    className="absolute inset-0 cursor-pointer opacity-0"
                    disabled={isPending}
                  />
                  {file ? (
                    <div className="flex items-center gap-3 w-full">
                      <div className="flex h-10 w-10 items-center justify-center rounded-md bg-primary/10 text-primary">
                        <FileText className="h-6 w-6" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium truncate">
                          {file.name}
                        </p>
                        <p className="text-xs text-muted-foreground">
                          {(file.size / 1024 / 1024).toFixed(2)} MB
                        </p>
                      </div>
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon-sm"
                        className="text-muted-foreground hover:text-destructive"
                        onClick={(e) => {
                          e.stopPropagation();
                          setFile(null);
                        }}
                      >
                        <X className="h-4 w-4" />
                      </Button>
                    </div>
                  ) : (
                    <div className="flex flex-col items-center gap-1 text-center">
                      <Upload className="h-6 w-6 text-muted-foreground" />
                      <div className="text-sm font-medium">
                        Click or drag to upload PDF
                      </div>
                      <div className="text-xs text-muted-foreground">
                        Maximum file size: 10MB
                      </div>
                    </div>
                  )}
                </div>
              </Field>

              {/* Info Box */}
              <div className="rounded-lg border border-blue-200 bg-blue-50 p-3 text-sm text-blue-900 dark:border-blue-900 dark:bg-blue-950 dark:text-blue-100">
                <p className="font-medium mb-1">Processing Information</p>
                <ul className="list-disc list-inside space-y-1 text-xs">
                  <li>The submission will be automatically graded using AI</li>
                  <li>OCR will extract student answers from the scanned sheet</li>
                  <li>Processing may take 1-2 minutes depending on file size</li>
                  <li>
                    You can review and adjust grades manually after processing
                  </li>
                </ul>
              </div>
            </FieldGroup>
          </FieldSet>

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => setOpen(false)}
              disabled={isPending}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isPending}>
              {isPending ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Uploading...
                </>
              ) : (
                "Upload & Process"
              )}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

