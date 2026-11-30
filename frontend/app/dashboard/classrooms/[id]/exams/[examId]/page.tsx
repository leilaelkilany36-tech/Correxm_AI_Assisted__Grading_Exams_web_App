"use client";

import { useParams, useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  Calendar,
  FileText,
  GraduationCap,
  LayoutDashboard,
  Settings,
  Users,
  AlertCircle,
  Loader2,
  ExternalLink,
} from "lucide-react";
import Link from "next/link";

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
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Skeleton } from "@/components/ui/skeleton";
import { Streamdown } from "streamdown";
import rehypeKatex from "rehype-katex";
import remarkMath from "remark-math";
import { ExamQuestionEditor } from "@/components/dashboard/exams/exam-question-editor";

export default function ExamDetailsPage() {
  const params = useParams();
  const router = useRouter();
  const classroomId = params.id as string;
  const examId = params.examId as string;

  const {
    data: examResponse,
    isLoading,
    error,
  } = useQuery({
    queryKey: ["exam", examId],
    queryFn: () => api.exams.getById(examId, true), // Include structure
    refetchInterval: (query) => {
      const exam = query.state.data?.data;
      // Poll every 3 seconds if exam has no sections (OCR still processing)
      if (exam && (!exam.sections || exam.sections.length === 0)) {
        return 3000;
      }
      return false;
    },
  });

  const exam = examResponse?.data;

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
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="lg:col-span-2 space-y-6">
            <Skeleton className="h-[600px] w-full rounded-xl" />
          </div>
          <div className="space-y-6">
            <Skeleton className="h-48 w-full rounded-xl" />
            <Skeleton className="h-64 w-full rounded-xl" />
          </div>
        </div>
      </div>
    );
  }

  if (error || !exam) {
    return (
      <div className="space-y-6">
        <Button
          variant="ghost"
          size="sm"
          nativeButton={false}
          render={<Link href={`/dashboard/classrooms/${classroomId}`} />}
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Classroom
        </Button>
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Error</AlertTitle>
          <AlertDescription>
            Failed to load exam details. It might have been deleted or you don&apos;t
            have permission to view it.
          </AlertDescription>
        </Alert>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div className="flex items-center gap-4">
          <Button
            variant="outline"
            size="icon"
            nativeButton={false}
            render={<Link href={`/dashboard/classrooms/${classroomId}`} />}
          >
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-bold tracking-tight">
                {exam.title}
              </h1>
              <Badge
                variant={exam.type === "qcm" ? "indigo" : "purple"}
                className="uppercase"
              >
                {exam.type}
              </Badge>
            </div>
            <p className="text-muted-foreground flex items-center gap-2 mt-1">
              <Calendar className="h-3.5 w-3.5" />
              Created on {new Date(exam.createdAt).toLocaleDateString()}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" className="gap-2">
            <Settings className="h-4 w-4" />
            Edit Exam
          </Button>
          <Button
            className="gap-2"
            nativeButton={false}
            render={
              <Link
                href={`/dashboard/classrooms/${classroomId}/exams/${examId}/submissions`}
              />
            }
          >
            <LayoutDashboard className="h-4 w-4" />
            View Submissions
          </Button>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Main Content - PDF Preview & Transcription */}
        <div className="lg:col-span-2 space-y-6">
          <Tabs defaultValue="preview" className="w-full">
            <TabsList className="grid w-full grid-cols-3">
              <TabsTrigger value="preview" className="gap-2">
                <FileText className="h-4 w-4" />
                PDF Preview
              </TabsTrigger>
              <TabsTrigger value="structure" className="gap-2">
                <LayoutDashboard className="h-4 w-4" />
                Structure
              </TabsTrigger>
              <TabsTrigger value="transcript" className="gap-2">
                <FileText className="h-4 w-4" />
                Raw Transcript
              </TabsTrigger>
            </TabsList>

            <TabsContent value="preview" className="mt-4">
              <Card className="overflow-hidden border-2 p-0">
                <CardHeader className="bg-muted/50 py-3 px-4 flex flex-row items-center justify-between space-y-0">
                  <div className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-primary" />
                    <CardTitle className="text-sm font-medium">
                      Exam Document Preview
                    </CardTitle>
                  </div>
                  {exam.pdfUrl && (
                    <Button
                      variant="ghost"
                      size="icon-sm"
                      nativeButton={false}
                      render={
                        <a
                          href={exam.pdfUrl}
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
                  {exam.pdfUrl ? (
                    <iframe
                      src={`${exam.pdfUrl}#toolbar=0`}
                      className="w-full h-200 border-none"
                      title="Exam PDF Preview"
                    />
                  ) : (
                    <Empty className="border-none bg-transparent">
                      <EmptyHeader>
                        <EmptyMedia variant="icon">
                          <FileText className="size-6" />
                        </EmptyMedia>
                        <EmptyTitle>No PDF available</EmptyTitle>
                        <EmptyDescription>
                          This exam doesn&apos;t have an associated PDF document.
                        </EmptyDescription>
                      </EmptyHeader>
                    </Empty>
                  )}
                </CardContent>
              </Card>
            </TabsContent>

            <TabsContent value="structure" className="mt-4">
              <Card className="border-2">
                <CardHeader>
                  <CardTitle className="text-sm font-medium flex items-center gap-2">
                    <LayoutDashboard className="h-4 w-4 text-primary" />
                    Exam Structure
                  </CardTitle>
                  <CardDescription>
                    Sections and questions extracted from the exam
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  {exam.sections && exam.sections.length > 0 ? (
                    <div className="space-y-6">
                      {exam.sections.map((section, sectionIdx) => (
                        <div
                          key={section.id}
                          className="border rounded-lg overflow-hidden"
                        >
                          <div className="bg-muted px-4 py-3 flex items-center justify-between">
                            <div className="flex items-center gap-3">
                              <Badge variant="outline" className="font-mono">
                                {sectionIdx + 1}
                              </Badge>
                              <h3 className="font-semibold">{section.title}</h3>
                              <Badge
                                variant={
                                  section.type === "qcm"
                                    ? "indigo"
                                    : section.type === "written"
                                      ? "purple"
                                      : "default"
                                }
                              >
                                {section.type.toUpperCase()}
                              </Badge>
                            </div>
                            {section.points && (
                              <div className="text-sm text-muted-foreground">
                                {section.points} pts
                              </div>
                            )}
                          </div>

                          <div className="p-4 space-y-4">
                            {section.questions && section.questions.length > 0 ? (
                              section.questions.map((question) => (
                                <ExamQuestionEditor
                                  key={question.id}
                                  question={question}
                                  examId={examId}
                                  editable={true}
                                />
                              ))
                            ) : (
                              <p className="text-sm text-muted-foreground italic">
                                No questions in this section
                              </p>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="flex flex-col items-center justify-center py-12 text-center">
                      <Loader2 className="h-8 w-8 text-muted-foreground animate-spin mb-4" />
                      <p className="text-muted-foreground">
                        Structure is being processed by AI...
                      </p>
                      <p className="text-xs text-muted-foreground mt-2">
                        Questions and sections will appear once OCR is complete.
                      </p>
                    </div>
                  )}
                </CardContent>
              </Card>
            </TabsContent>

            <TabsContent value="transcript" className="mt-4">
              <Card className="border-2">
                <CardHeader>
                  <CardTitle className="text-sm font-medium flex items-center gap-2">
                    <FileText className="h-4 w-4 text-primary" />
                    AI Generated Transcription
                  </CardTitle>
                  <CardDescription>
                    Markdown output from OCR transcription
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  {exam.examTranscript ? (
                    <div className="prose prose-sm dark:prose-invert max-w-none bg-muted/30 p-6 rounded-lg border font-mono text-xs whitespace-pre-wrap overflow-auto max-h-150">
                      <Streamdown
                        remarkPlugins={[remarkMath]}
                        rehypePlugins={[
                          [rehypeKatex, { errorColor: "#dc2626" }],
                        ]}
                      >
                        {exam.examTranscript}
                      </Streamdown>
                    </div>
                  ) : (
                    <div className="flex flex-col items-center justify-center py-12 text-center">
                      <Loader2 className="h-8 w-8 text-muted-foreground animate-spin mb-4" />
                      <p className="text-muted-foreground">
                        Transcription is being processed by AI...
                      </p>
                      <p className="text-xs text-muted-foreground mt-2">
                        This may take a minute depending on the document size.
                      </p>
                    </div>
                  )}
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </div>

        {/* Sidebar - Stats & Info */}
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Exam Information</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-1">
                  <p className="text-xs text-muted-foreground uppercase font-semibold tracking-wider">
                    Total Score
                  </p>
                  <p className="text-2xl font-bold">{exam.totalScore} pts</p>
                </div>
                <div className="space-y-1">
                  <p className="text-xs text-muted-foreground uppercase font-semibold tracking-wider">
                    Sections
                  </p>
                  <p className="text-2xl font-bold">
                    {exam.sectionsCount || exam.sections?.length || 0}
                  </p>
                </div>
              </div>

              <Separator />

              <div className="space-y-3">
                <div className="flex items-center justify-between text-sm">
                  <div className="flex items-center gap-2 text-muted-foreground">
                    <Users className="h-4 w-4" />
                    <span>Submissions</span>
                  </div>
                  <span className="font-medium">
                    {exam.submissionsCount || 0}
                  </span>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <div className="flex items-center gap-2 text-muted-foreground">
                    <GraduationCap className="h-4 w-4" />
                    <span>Avg. Score</span>
                  </div>
                  <span className="font-medium">-- / {exam.totalScore}</span>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Grading Criteria</CardTitle>
              <CardDescription>
                Instructions for the AI correction model
              </CardDescription>
            </CardHeader>
            <CardContent>
              {exam.gradingCriteria ? (
                <div className="text-sm text-muted-foreground whitespace-pre-wrap bg-muted/30 p-4 rounded-lg border">
                  {exam.gradingCriteria}
                </div>
              ) : (
                <p className="text-sm text-muted-foreground italic">
                  No specific grading criteria provided.
                </p>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
