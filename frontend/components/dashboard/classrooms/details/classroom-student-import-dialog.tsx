"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Download,
  FileText,
  Loader2,
  Upload,
  AlertCircle,
  CheckCircle2,
} from "lucide-react";
import { toast } from "sonner";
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
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { AxiosError } from "axios";

interface ClassroomStudentImportDialogProps {
  classroomId: string;
}

export function ClassroomStudentImportDialog({
  classroomId,
}: ClassroomStudentImportDialogProps) {
  const [open, setOpen] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const queryClient = useQueryClient();

  const { mutate: importStudents, isPending } = useMutation({
    mutationFn: (file: File) =>
      api.classrooms.bulkEnrollStudents(classroomId, file),
    onSuccess: (data) => {
      if (!data?.data) {
        toast.error("Invalid response from server");
        return;
      }
      if (data.data.failed > 0) {
        toast.warning(
          `Imported ${data.data.success} students. ${data.data.failed} failed.`,
          {
            description: data.data.errors.join("\n"),
          },
        );
      } else {
        toast.success(`Successfully imported ${data.data.success} students.`);
      }
      queryClient.invalidateQueries({
        queryKey: ["classroom-students", classroomId],
      });
      setOpen(false);
      setFile(null);
    },
    onError: (error: AxiosError<{ error: string }>) => {
      toast.error(error.response?.data?.error || "Failed to import students");
    },
  });

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0];
      if (
        selectedFile.type !== "text/csv" &&
        !selectedFile.name.endsWith(".csv")
      ) {
        toast.error("Please upload a CSV file");
        return;
      }
      setFile(selectedFile);
    }
  };

  const handleDownloadTemplate = () => {
    const headers = ["name", "email", "exam_number"];
    const csvContent = headers.join(",") + "\n";
    const blob = new Blob([csvContent], { type: "text/csv" });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "classroom_students_template.csv";
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const handleImport = () => {
    if (file) {
      importStudents(file);
    }
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={<Button variant="outline" className="gap-2" />}>
        <Upload className="h-4 w-4" />
        Import CSV
      </DialogTrigger>
      <DialogContent className="sm:max-w-106.25">
        <DialogHeader>
          <DialogTitle>Import Students</DialogTitle>
          <DialogDescription>
            Upload a CSV file to enroll multiple students at once.
          </DialogDescription>
        </DialogHeader>

        <div className="grid gap-4 py-4">
          <div className="flex flex-col gap-2">
            <Button
              type="button"
              variant="outline"
              className="w-full justify-start"
              onClick={handleDownloadTemplate}
            >
              <Download className="mr-2 h-4 w-4" />
              Download CSV Template
            </Button>
            <p className="text-xs text-muted-foreground">
              The CSV should have headers: name, email, exam_number
            </p>
          </div>

          <div
            className={`relative flex flex-col items-center justify-center rounded-lg border-2 border-dashed p-6 transition-colors ${
              file
                ? "border-primary bg-primary/5"
                : "border-muted-foreground/25 hover:border-primary/50"
            }`}
          >
            <input
              type="file"
              accept=".csv"
              onChange={handleFileChange}
              className="absolute inset-0 cursor-pointer opacity-0"
              disabled={isPending}
            />
            {file ? (
              <div className="flex flex-col items-center gap-2 text-center">
                <FileText className="h-8 w-8 text-primary" />
                <div className="text-sm font-medium">{file.name}</div>
                <div className="text-xs text-muted-foreground">
                  {(file.size / 1024).toFixed(2)} KB
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  className="mt-2 h-7 text-xs text-destructive hover:text-destructive"
                  onClick={(e) => {
                    e.stopPropagation();
                    setFile(null);
                  }}
                >
                  Remove file
                </Button>
              </div>
            ) : (
              <div className="flex flex-col items-center gap-2 text-center">
                <Upload className="h-8 w-8 text-muted-foreground" />
                <div className="text-sm font-medium">
                  Click or drag to upload
                </div>
                <div className="text-xs text-muted-foreground">
                  CSV files only
                </div>
              </div>
            )}
          </div>

          {file && (
            <Alert className="bg-primary/5 border-primary/20">
              <CheckCircle2 className="h-4 w-4 text-primary" />
              <AlertTitle>File ready</AlertTitle>
              <AlertDescription>
                Click &quot;Import Students&quot; to process the file.
              </AlertDescription>
            </Alert>
          )}
        </div>

        <DialogFooter>
          <Button
            variant="outline"
            onClick={() => setOpen(false)}
            disabled={isPending}
          >
            Cancel
          </Button>
          <Button onClick={handleImport} disabled={!file || isPending}>
            {isPending ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Importing...
              </>
            ) : (
              "Import Students"
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
