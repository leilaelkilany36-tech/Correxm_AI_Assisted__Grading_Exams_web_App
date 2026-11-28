"use client";

import { useState } from "react";
import { useForm, Controller } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { Plus, Loader2, Upload, FileText, X } from "lucide-react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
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
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { Field, FieldGroup, FieldSet, FieldError } from "@/components/ui/field";
import {
  InputGroup,
  InputGroupAddon,
  InputGroupText,
  InputGroupTextarea,
} from "@/components/ui/input-group";

const formSchema = z.object({
  title: z
    .string()
    .min(3, "Title must be at least 3 characters.")
    .max(100, "Title must be at most 100 characters."),
  type: z.enum(["qcm", "written"]),
  totalScore: z.coerce
    .number()
    .min(1, "Total score must be at least 1.")
    .default(20),
  gradingCriteria: z
    .string()
    .max(5000, "Grading criteria must be at most 5000 characters.")
    .optional(),
});

type FormData = z.infer<typeof formSchema>;

interface ExamCreationDialogProps {
  classroomId: string;
  trigger?: React.ReactNode;
}

const EXAM_TYPES = [
  { value: "written", label: "Written" },
  { value: "qcm", label: "QCM (Multiple Choice)" },
];

export function ExamCreationDialog({
  classroomId,
  trigger,
}: ExamCreationDialogProps) {
  const [open, setOpen] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const queryClient = useQueryClient();

  const form = useForm({
    resolver: zodResolver(formSchema),
    defaultValues: {
      title: "",
      type: "written",
      totalScore: 20,
      gradingCriteria: "",
    },
  });

  const { mutateAsync: createExam, isPending } = useMutation({
    mutationFn: (data: FormData) =>
      api.exams.create({
        classroom_id: classroomId,
        title: data.title,
        type: data.type,
        grading_criteria: data.gradingCriteria,
        total_score: data.totalScore,
        file: file || undefined,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["classroom-exams", classroomId],
      });
      toast.success("Exam created successfully!");
      setOpen(false);
      form.reset();
      setFile(null);
    },
    onError: (error: AxiosError<{ error: string }>) => {
      toast.error(error.response?.data?.error || "Failed to create exam");
    },
  });

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0];
      if (selectedFile.type !== "application/pdf") {
        toast.error("Please upload a PDF file");
        return;
      }
      setFile(selectedFile);
    }
  };

  const onSubmit = async (data: FormData) => {
    await createExam(data);
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
            {/* @ts-expect-error base-ui attend un ReactElement, mais trigger est typé ReactNode */}
      <DialogTrigger render={trigger || <Button size="sm" className="gap-2" />}>
        {!trigger && (
          <>
            <Plus className="h-4 w-4" />
            Create Exam
          </>
        )}
      </DialogTrigger>
      <DialogContent className="sm:max-w-150 overflow-y-auto max-h-[90vh]">
        <form onSubmit={form.handleSubmit(onSubmit)}>
          <DialogHeader>
            <DialogTitle>Create New Exam</DialogTitle>
            <DialogDescription>
              Set up a new exam or assignment for this classroom.
            </DialogDescription>
          </DialogHeader>

          <FieldSet className="py-4">
            <FieldGroup>
              <Controller
                name="title"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <Label htmlFor="exam-title">Exam Title</Label>
                    <Input
                      {...field}
                      id="exam-title"
                      placeholder="e.g., Midterm Exam - Data Structures"
                      aria-invalid={fieldState.invalid}
                    />
                    {fieldState.invalid && (
                      <FieldError errors={[fieldState.error]} />
                    )}
                  </Field>
                )}
              />

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <Controller
                  name="type"
                  control={form.control}
                  render={({ field, fieldState }) => (
                    <Field data-invalid={fieldState.invalid}>
                      <Label htmlFor="exam-type">Exam Type</Label>
                      <Select
                        onValueChange={field.onChange}
                        value={field.value}
                      >
                        <SelectTrigger id="exam-type">
                          <SelectValue
                            render={(props, state) => (
                              <span {...props}>
                                {EXAM_TYPES.find(
                                  (item) => item.value === state.value,
                                )?.label || "Select a type"}
                              </span>
                            )}
                          />
                        </SelectTrigger>
                        <SelectContent>
                          {EXAM_TYPES.map((item) => (
                            <SelectItem key={item.value} value={item.value}>
                              {item.label}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      {fieldState.invalid && (
                        <FieldError errors={[fieldState.error]} />
                      )}
                    </Field>
                  )}
                />

                <Controller
                  name="totalScore"
                  control={form.control}
                  render={({ field, fieldState }) => (
                    <Field data-invalid={fieldState.invalid}>
                      <Label htmlFor="total-score">Total Score</Label>
                      <Input
                        id="total-score"
                        type="number"
                        {...field}
                          value={(field.value as string | number | undefined) ?? ""}
                      />
                      {fieldState.invalid && (
                        <FieldError errors={[fieldState.error]} />
                      )}
                    </Field>
                  )}
                />
              </div>

              <Field>
                <Label>Exam PDF (Optional)</Label>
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
                        PDF files only
                      </div>
                    </div>
                  )}
                </div>
              </Field>

              <Controller
                name="gradingCriteria"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <Label htmlFor="grading-criteria">
                      Grading Criteria (Optional)
                    </Label>
                    <InputGroup>
                      <InputGroupTextarea
                        id="grading-criteria"
                        {...field}
                        placeholder="Describe how the exam should be graded. For QCM, specify the scoring system (e.g., +1 for correct, -0.25 for wrong)."
                        rows={4}
                        maxLength={5000}
                        className="resize-none h-28 max-h-28"
                        aria-invalid={fieldState.invalid}
                      />
                      <InputGroupAddon align="block-end">
                        <InputGroupText>
                          {field.value?.length || 0}
                          /5000 characters
                        </InputGroupText>
                      </InputGroupAddon>
                    </InputGroup>
                    {fieldState.invalid && (
                      <FieldError errors={[fieldState.error]} />
                    )}
                  </Field>
                )}
              />
            </FieldGroup>
          </FieldSet>

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => setOpen(false)}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isPending}>
              {isPending ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Creating...
                </>
              ) : (
                "Create Exam"
              )}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
