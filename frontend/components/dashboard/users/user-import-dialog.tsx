"use client";

import { useState, useRef } from "react";
import {
  Upload,
  FileText,
  Download,
  AlertCircle,
  CheckCircle2,
  XCircle,
} from "lucide-react";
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
import { useMutation, useQueryClient } from "@tanstack/react-query";
import api from "@/lib/api-client";
import { Spinner } from "@/components/ui/spinner";
import { toast } from "sonner";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { ScrollArea } from "@/components/ui/scroll-area";

export function UserImportDialog() {
  const [open, setOpen] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [importResult, setImportResult] = useState<{
    success: number;
    failed: number;
    errors: string[];
  } | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const queryClient = useQueryClient();

  const { mutateAsync: importUsers, isPending } = useMutation({
    mutationKey: ["importUsers"],
    mutationFn: async (file: File) => {
      const response = await api.users.bulkImport(file);
      return response.data;
    },
    onSuccess(data) {
      queryClient.invalidateQueries({ queryKey: ["users"] });
      if (data) {
        setImportResult(data);
        if (data.failed === 0) {
          toast.success(`Successfully imported ${data.success} users!`);
        } else if (data.success > 0) {
          toast.warning(
            `Imported ${data.success} users, but ${data.failed} failed.`,
          );
        } else {
          toast.error("Failed to import any users.");
        }
      }
    },
    onError(error: any) {
      toast.error(error.response?.data?.error || "Failed to import users");
    },
  });

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0];
      if (!selectedFile.name.endsWith(".csv")) {
        toast.error("Please select a CSV file");
        return;
      }
      setFile(selectedFile);
      setImportResult(null);
    }
  };

  const handleUpload = async () => {
    if (!file) return;
    await importUsers(file);
  };

  const downloadTemplate = () => {
    const headers = "name,email,role\n";
    const example =
      "John Doe,john@example.com,student\nJane Smith,jane@example.com,teacher";
    const blob = new Blob([headers + example], { type: "text/csv" });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "user_import_template.csv";
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const reset = () => {
    setFile(null);
    setImportResult(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  return (
    <Dialog
      open={open}
      onOpenChange={(val) => {
        setOpen(val);
        if (!val) reset();
      }}
    >
      <DialogTrigger render={<Button variant="outline" className="gap-2" />}>
        <Upload className="h-4 w-4" />
        Import CSV
      </DialogTrigger>
      <DialogContent className="sm:max-w-125">
        <DialogHeader>
          <DialogTitle>Import Users</DialogTitle>
          <DialogDescription>
            Upload a CSV file to import multiple users at once.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {!importResult ? (
            <>
              <div
                className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
                  file
                    ? "border-primary bg-primary/5"
                    : "border-muted-foreground/25"
                }`}
                onClick={() => fileInputRef.current?.click()}
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  if (e.dataTransfer.files && e.dataTransfer.files[0]) {
                    const droppedFile = e.dataTransfer.files[0];
                    if (droppedFile.name.endsWith(".csv")) {
                      setFile(droppedFile);
                    } else {
                      toast.error("Please drop a CSV file");
                    }
                  }
                }}
              >
                <input
                  type="file"
                  ref={fileInputRef}
                  onChange={handleFileChange}
                  accept=".csv"
                  className="hidden"
                />
                <div className="flex flex-col items-center gap-2 cursor-pointer">
                  <div className="p-3 rounded-full bg-muted">
                    <FileText className="h-6 w-6 text-muted-foreground" />
                  </div>
                  {file ? (
                    <div className="space-y-1">
                      <p className="text-sm font-medium">{file.name}</p>
                      <p className="text-xs text-muted-foreground">
                        {(file.size / 1024).toFixed(2)} KB
                      </p>
                    </div>
                  ) : (
                    <div className="space-y-1">
                      <p className="text-sm font-medium">
                        Click or drag to upload
                      </p>
                      <p className="text-xs text-muted-foreground">
                        CSV files only
                      </p>
                    </div>
                  )}
                </div>
              </div>

              <Button
                variant="link"
                size="sm"
                className="px-0 gap-2 h-auto text-muted-foreground"
                onClick={downloadTemplate}
              >
                <Download className="h-3 w-3" />
                Download CSV template
              </Button>

              <div className="text-xs text-muted-foreground space-y-1">
                <p className="font-medium">CSV Format:</p>
                <p>• Headers: name, email, role (password is optional)</p>
                <p>• Roles: student, teacher, admin (default: student)</p>
                <p>
                  • Default Password:{" "}
                  <strong>ENSIASD{new Date().getFullYear()}</strong> (if not
                  provided)
                </p>
              </div>
            </>
          ) : (
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="flex items-center gap-3 p-3 rounded-lg bg-emerald-600/10 border border-emerald-600/20">
                  <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                  <div>
                    <p className="text-sm font-medium text-emerald-600">
                      Success
                    </p>
                    <p className="text-2xl font-bold">{importResult.success}</p>
                  </div>
                </div>
                <div className="flex items-center gap-3 p-3 rounded-lg bg-destructive/15 border border-destructive/20">
                  <XCircle className="h-5 w-5 text-destructive" />
                  <div>
                    <p className="text-sm font-medium text-destructive">
                      Failed
                    </p>
                    <p className="text-2xl font-bold">{importResult.failed}</p>
                  </div>
                </div>
              </div>

              {importResult.errors.length > 0 && (
                <div className="space-y-2">
                  <p className="text-sm font-medium flex items-center gap-2">
                    <AlertCircle className="h-4 w-4 text-destructive" />
                    Import Errors
                  </p>
                  <ScrollArea className="h-37.5 w-full rounded-md border p-2">
                    <ul className="space-y-1">
                      {importResult.errors.map((error, i) => (
                        <li
                          key={i}
                          className="text-xs text-destructive py-1 border-b last:border-0 border-destructive/10"
                        >
                          {error}
                        </li>
                      ))}
                    </ul>
                  </ScrollArea>
                </div>
              )}
            </div>
          )}
        </div>

        <DialogFooter>
          {!importResult ? (
            <>
              <Button variant="ghost" onClick={() => setOpen(false)}>
                Cancel
              </Button>
              <Button onClick={handleUpload} disabled={!file || isPending}>
                {isPending ? (
                  <>
                    <Spinner className="mr-2 h-4 w-4" />
                    Importing...
                  </>
                ) : (
                  "Start Import"
                )}
              </Button>
            </>
          ) : (
            <Button onClick={() => setOpen(false)} className="w-full">
              Close
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
