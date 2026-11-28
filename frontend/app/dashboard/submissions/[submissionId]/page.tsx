"use client";

import { useParams, useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import {
  ArrowLeft,
  CheckCircle2,
  XCircle,
  AlertCircle,
  FileText,
  User,
  Calendar,
  Award,
  Loader2,
  ExternalLink,
} from "lucide-react";
import Link from "next/link";
import { Streamdown } from "streamdown";
import rehypeKatex from "rehype-katex";
import remarkMath from "remark-math";

import { api } from "@/lib/api-client";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";

export default function SubmissionDetailPage() {
  const params = useParams();
  const router = useRouter();
  const submissionId = params.submissionId as string;
  const queryClient = useQueryClient();
  const [editedTranscript, setEditedTranscript] = useState("");

  const {
    data: submissionResponse,
    isLoading,
    error,
  } = useQuery({
    queryKey: ["submission", submissionId],
    queryFn: () => api.submissions.getById(submissionId),
    refetchInterval: (query) => {
      const submission = query.state.data?.data;
      // Poll while the task is queued or actively processing.
      if (
        submission?.status === "PENDING_PROCESSING" ||
        submission?.status === "PROCESSING"
      ) {
        return 3000;
      }
      // Otherwise don't poll
      return false;
    },
  });

  const submission = submissionResponse?.data;
  const validationMutation = useMutation({
    mutationFn: () => api.submissions.validateTranscription(
      submissionId,
      editedTranscript,
    ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["submission", submissionId] });
    },
  });

  useEffect(() => {
    if (submission?.status === "TRANSCRIPTION_A_VERIFIER") {
      setEditedTranscript(submission.submissionTranscript ?? "");
    }
  }, [submission?.status, submission?.submissionTranscript]);

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-4">
          <Skeleton className="h-10 w-10 rounded-md" />
          <div className="space-y-2">
            <Skeleton className="h-8 w-64" />
            <Skeleton className="h-4 w-32" />
          </div>
        </div>
        <Skeleton className="h-[600px] w-full rounded-xl" />
      </div>
    );
  }

  if (error || !submission) {
    return (
      <div className="space-y-6">
        <Button
          variant="ghost"
          size="sm"
          className="gap-2"
          onClick={() => router.back()}
        >
          <ArrowLeft className="h-4 w-4" />
          Back
        </Button>
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Error</AlertTitle>
          <AlertDescription>
            Failed to load submission details. Please try again later.
          </AlertDescription>
        </Alert>
      </div>
    );
  }

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "GRADED":
        return <Badge variant="success">Graded</Badge>;
      case "PENDING_PROCESSING":
      case "PROCESSING":
        return <Badge variant="secondary">Processing</Badge>;
      case "TRANSCRIPTION_A_VERIFIER":
        return <Badge variant="warning">Transcription à vérifier</Badge>;
      case "NEEDS_MANUAL_REVIEW":
        return <Badge variant="warning">Needs Review</Badge>;
      case "FAILED":
        return <Badge variant="destructive">Failed</Badge>;
      case "PUBLISHED":
        return <Badge variant="indigo">Published</Badge>;
      default:
        return <Badge variant="outline">{status}</Badge>;
    }
  };

  // Get all questions from all sections
  const allQuestions = submission.sections?.flatMap(s => s.questions || []) || [];
  const totalAnswered = allQuestions.filter(q => q.isAnswered).length;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div className="flex items-center gap-4">
          <Button variant="outline" size="icon" onClick={() => router.back()}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-bold tracking-tight">
                Submission Details
              </h1>
              {getStatusBadge(submission.status)}
            </div>
            <p className="text-muted-foreground mt-1">
              Review student answers and AI feedback
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" className="gap-2">
            <FileText className="h-4 w-4" />
            Download PDF
          </Button>
          <Button className="gap-2">
            <Award className="h-4 w-4" />
            Publish Grade
          </Button>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Main Content - Answers */}
        <div className="lg:col-span-2 space-y-6">
          {submission.status === "TRANSCRIPTION_A_VERIFIER" && (
            <Card>
              <CardHeader>
                <CardTitle>Transcription à vérifier</CardTitle>
                <CardDescription>
                  Corrigez le texte OCR avant de lancer la structuration et la notation.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <Textarea
                  value={editedTranscript}
                  onChange={(event) => setEditedTranscript(event.target.value)}
                  className="min-h-64"
                />
                {validationMutation.isError && (
                  <p className="text-sm text-destructive">
                    La validation de la transcription a échoué.
                  </p>
                )}
                <Button
                  onClick={() => validationMutation.mutate()}
                  disabled={
                    validationMutation.isPending ||
                    editedTranscript.trim().length === 0
                  }
                >
                  {validationMutation.isPending
                    ? "Validation..."
                    : "Valider et lancer la notation"}
                </Button>
              </CardContent>
            </Card>
          )}
          <Tabs defaultValue="answers" className="w-full">
            <TabsList className="grid w-full grid-cols-3">
              <TabsTrigger value="answers">Answers & Feedback</TabsTrigger>
              <TabsTrigger value="preview">Student Sheet</TabsTrigger>
              <TabsTrigger value="transcript">Raw Transcript</TabsTrigger>
            </TabsList>

            <TabsContent value="answers" className="mt-4 space-y-6">
              {!submission.sections || submission.sections.length === 0 ? (
                <Card>
                  <CardContent className="flex flex-col items-center justify-center py-12">
                    <Loader2 className="h-8 w-8 text-muted-foreground animate-spin mb-4" />
                    <p className="text-muted-foreground">
                      Answers are being processed...
                    </p>
                  </CardContent>
                </Card>
              ) : (
                submission.sections.map((section) => (
                  <div key={section.id} className="space-y-4">
                    {/* Section Header */}
                    <div className="flex items-center gap-2 pb-2 border-b">
                      <h3 className="text-lg font-semibold">{section.title}</h3>
                      <Badge variant="outline" className="text-xs">
                        {section.type.toUpperCase()}
                      </Badge>
                    </div>

                    {/* Questions */}
                    {section.questions?.map((question) => (
                      <Card key={question.id}>
                        <CardHeader>
                          <div className="flex items-start justify-between">
                            <div className="flex-1">
                              <CardTitle className="text-base flex items-center gap-2">
                                Question {question.questionNumber}
                                {question.isCorrect === true && (
                                  <CheckCircle2 className="h-4 w-4 text-green-600" />
                                )}
                                {question.isCorrect === false && (
                                  <XCircle className="h-4 w-4 text-red-600" />
                                )}
                                {question.isCorrect === null && (
                                  <AlertCircle className="h-4 w-4 text-yellow-600" />
                                )}
                              </CardTitle>
                              {question.questionText && (
                                <p className="text-sm text-muted-foreground mt-1">
                                  {question.questionText.substring(0, 100)}
                                  {question.questionText.length > 100 ? "..." : ""}
                                </p>
                              )}
                            </div>
                            <div className="text-right">
                              <div className="text-sm font-semibold">
                                {question.score !== null && question.score !== undefined ? (
                                  <span
                                    className={
                                      question.isCorrect
                                        ? "text-green-600"
                                        : "text-red-600"
                                    }
                                  >
                                    {question.score} pts
                                  </span>
                                ) : (
                                  <span className="text-muted-foreground">
                                    Not graded
                                  </span>
                                )}
                              </div>
                            </div>
                          </div>
                        </CardHeader>
                        <CardContent className="space-y-4">
                          {/* Student Answer */}
                          <div>
                            <h4 className="text-sm font-medium mb-2">
                              Student Answer:
                            </h4>
                            <div className="bg-muted/50 p-3 rounded-lg">
                              {question.studentAnswer ? (
                                <div className="prose prose-sm dark:prose-invert max-w-none">
                                  <Streamdown
                                    remarkPlugins={[remarkMath]}
                                    rehypePlugins={[
                                      [rehypeKatex, { errorColor: "#dc2626" }],
                                    ]}
                                  >
                                    {question.studentAnswer}
                                  </Streamdown>
                                </div>
                              ) : (
                                <p className="text-sm text-muted-foreground italic">
                                  No answer provided
                                </p>
                              )}
                            </div>
                          </div>

                          {/* AI Feedback */}
                          {question.feedback && (
                            <div>
                              <h4 className="text-sm font-medium mb-2">
                                Feedback:
                              </h4>
                              <div
                                className={`p-3 rounded-lg border ${
                                  question.isCorrect
                                    ? "bg-green-50 border-green-200 dark:bg-green-950 dark:border-green-900"
                                    : question.isCorrect === false
                                      ? "bg-red-50 border-red-200 dark:bg-red-950 dark:border-red-900"
                                      : "bg-yellow-50 border-yellow-200 dark:bg-yellow-950 dark:border-yellow-900"
                                }`}
                              >
                                <p className="text-sm">{question.feedback}</p>
                              </div>
                            </div>
                          )}
                        </CardContent>
                      </Card>
                    ))}
                  </div>
                ))
              )}
            </TabsContent>

            <TabsContent value="preview" className="mt-4">
              <Card className="overflow-hidden border-2 p-0">
                <CardHeader className="bg-muted/50 py-3 px-4 flex flex-row items-center justify-between space-y-0">
                  <div className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-primary" />
                    <CardTitle className="text-sm font-medium">
                      Student Exam Sheet
                    </CardTitle>
                  </div>
                  {submission.fileUrl && (
                    <Button
                      variant="ghost"
                      size="icon-sm"
                      render={
                        <a
                          href={submission.fileUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                        />
                      }
                    >
                      <ExternalLink className="h-4 w-4" />
                    </Button>
                  )}
                </CardHeader>
                <CardContent className="p-0 bg-muted/20 min-h-150 flex items-center justify-center">
                  {submission.fileUrl ? (
                    <iframe
                      src={`${submission.fileUrl}#toolbar=0`}
                      className="w-full h-200 border-none"
                      title="Student Exam Sheet Preview"
                    />
                  ) : (
                    <div className="flex flex-col items-center justify-center py-12 text-center">
                      <FileText className="h-12 w-12 text-muted-foreground mb-4" />
                      <p className="text-muted-foreground font-medium">
                        No submission file available
                      </p>
                      <p className="text-sm text-muted-foreground mt-2">
                        The student&apos;s exam sheet could not be found
                      </p>
                    </div>
                  )}
                </CardContent>
              </Card>
            </TabsContent>

            <TabsContent value="transcript" className="mt-4">
              <Card>
                <CardHeader>
                  <CardTitle className="text-sm">OCR Raw Transcript</CardTitle>
                  <CardDescription>
                    Extracted text from the submitted exam sheet
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  {submission.submissionTranscript ? (
                    <div className="prose prose-sm dark:prose-invert max-w-none bg-muted/30 p-6 rounded-lg border font-mono text-xs whitespace-pre-wrap overflow-auto max-h-150">
                      <Streamdown
                        remarkPlugins={[remarkMath]}
                        rehypePlugins={[
                          [rehypeKatex, { errorColor: "#dc2626" }],
                        ]}
                      >
                        {submission.submissionTranscript}
                      </Streamdown>
                    </div>
                  ) : (
                    <div className="flex flex-col items-center justify-center py-12 text-center">
                      <Loader2 className="h-8 w-8 text-muted-foreground animate-spin mb-4" />
                      <p className="text-muted-foreground">
                        Transcript is being processed...
                      </p>
                    </div>
                  )}
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </div>

        {/* Sidebar - Info & Stats */}
        <div className="space-y-6">
          {/* Student Info */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Student Information</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex items-center gap-2">
                <User className="h-4 w-4 text-muted-foreground" />
                <div>
                  <p className="text-sm font-medium">
                    {submission.studentName}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {submission.studentEmail}
                  </p>
                </div>
              </div>
              <Separator />
              <div className="flex items-center gap-2 text-sm">
                <Calendar className="h-4 w-4 text-muted-foreground" />
                <span className="text-muted-foreground">Submitted:</span>
                <span className="font-medium">
                  {new Date(submission.createdAt).toLocaleDateString()}
                </span>
              </div>
            </CardContent>
          </Card>

          {/* Score Summary */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Score Summary</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="text-center p-4 bg-muted/50 rounded-lg">
                <p className="text-3xl font-bold">
                  {submission.totalScore?.toFixed(1) ?? "--"}
                </p>
                <p className="text-sm text-muted-foreground mt-1">
                  Total Points
                </p>
              </div>

              <Separator />

              <div className="space-y-2">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">
                    Questions Answered
                  </span>
                  <span className="font-medium">
                    {totalAnswered} / {allQuestions.length}
                  </span>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">AI Confidence</span>
                  <span className="font-medium">
                    {submission.confidence
                      ? `${(submission.confidence * 100).toFixed(0)}%`
                      : "--"}
                  </span>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
