"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Check, X, Loader2, Edit2, Save } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Streamdown } from "streamdown";
import rehypeKatex from "rehype-katex";
import remarkMath from "remark-math";
import { toast } from "sonner";
import { api, Question as ApiQuestion, SubQuestion } from "@/lib/api-client";

interface QuestionOption {
  id: string;
  text: string;
  isCorrect?: boolean;
}

interface ExamQuestionEditorProps {
  question: ApiQuestion;
  examId: string;
  editable?: boolean;
}

interface SubQuestionEditorProps {
  question: SubQuestion;
  examId: string;
  editable?: boolean;
}

export function ExamQuestionEditor({
  question,
  examId,
  editable = true,
}: ExamQuestionEditorProps) {
  const [isEditing, setIsEditing] = useState(false);
  const [editedOptions, setEditedOptions] = useState<QuestionOption[]>(
    question.options || [],
  );
  const queryClient = useQueryClient();

  const updateQuestionMutation = useMutation({
    mutationFn: async (options: QuestionOption[]) => {
      const response = await api.exams.updateQuestion(examId, question.id, {
        options,
      });
      return response;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["exam", examId] });
      toast.success("Question updated successfully");
      setIsEditing(false);
    },
    onError: (error: Error) => {
      toast.error(`Failed to update question: ${error.message}`);
    },
  });

  const toggleCorrectAnswer = (optionId: string) => {
    setEditedOptions((prev) =>
      prev.map((opt) =>
        opt.id === optionId ? { ...opt, isCorrect: !opt.isCorrect } : opt,
      ),
    );
  };

  const handleSave = () => {
    // Ensure at least one correct answer is selected for MCQ
    const hasCorrectAnswer = editedOptions.some((opt) => opt.isCorrect);
    if (!hasCorrectAnswer) {
      toast.error("Please select at least one correct answer");
      return;
    }
    updateQuestionMutation.mutate(editedOptions);
  };

  const handleCancel = () => {
    setEditedOptions(question.options || []);
    setIsEditing(false);
  };

  const hasCorrectAnswers = question.options?.some((opt: any) => opt.isCorrect);

  return (
    <div className="border-l-2 border-primary/20 pl-4 space-y-2">
      <div className="flex items-start justify-between gap-2">
        <div className="flex-1 space-y-2">
          <div className="flex items-center gap-2">
            <Badge variant="secondary" className="font-mono text-xs">
              Q{question.questionNumber}
            </Badge>
            <Badge variant="outline" className="text-xs">
              {question.type}
            </Badge>
            {question.type === "mcq" && !hasCorrectAnswers && (
              <Badge variant="destructive" className="text-xs">
                No correct answer set
              </Badge>
            )}
            {question.type === "mcq" && hasCorrectAnswers && (
              <Badge variant="success" className="text-xs">
                <Check className="h-3 w-3 mr-1" />
                Answer key set
              </Badge>
            )}
          </div>

          <div className="prose prose-sm dark:prose-invert max-w-none">
            <Streamdown
              remarkPlugins={[remarkMath]}
              rehypePlugins={[[rehypeKatex, { errorColor: "#dc2626" }]]}
            >
              {question.text}
            </Streamdown>
          </div>

          {/* MCQ Options */}
          {question.type === "mcq" && question.options && (
            <Card className="mt-3 p-0">
              <CardHeader className="pt-4 px-4 flex flex-row items-center justify-between space-y-0">
                <CardTitle className="text-sm font-medium">Options</CardTitle>
                {editable && !isEditing && (
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => setIsEditing(true)}
                  >
                    <Edit2 className="h-3 w-3 mr-1" />
                    Edit Answers
                  </Button>
                )}
                {isEditing && (
                  <div className="flex gap-2">
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={handleCancel}
                      disabled={updateQuestionMutation.isPending}
                    >
                      <X className="h-3 w-3 mr-1" />
                      Cancel
                    </Button>
                    <Button
                      size="sm"
                      onClick={handleSave}
                      disabled={updateQuestionMutation.isPending}
                    >
                      {updateQuestionMutation.isPending ? (
                        <Loader2 className="h-3 w-3 mr-1 animate-spin" />
                      ) : (
                        <Save className="h-3 w-3 mr-1" />
                      )}
                      Save
                    </Button>
                  </div>
                )}
              </CardHeader>
              <CardContent className="px-4 pb-4 space-y-2">
                {(isEditing ? editedOptions : (question.options as any[]))?.map(
                  (option: any) => (
                    <div
                      key={option.id}
                      className={`flex items-start gap-3 p-3 rounded-lg border-2 transition-colors ${
                        option.isCorrect
                          ? "bg-green-50 dark:bg-green-950/20 border-green-500"
                          : "bg-muted/30 border-muted"
                      } ${isEditing ? "cursor-pointer hover:border-primary" : ""}`}
                      onClick={() =>
                        isEditing && toggleCorrectAnswer(option.id)
                      }
                    >
                      <div className="flex items-center gap-2 shrink-0">
                        <div
                          className={`w-5 h-5 rounded-full border-2 flex items-center justify-center transition-colors ${
                            option.isCorrect
                              ? "bg-green-500 border-green-500"
                              : "border-muted-foreground/30"
                          }`}
                        >
                          {option.isCorrect && (
                            <Check className="h-3 w-3 text-white" />
                          )}
                        </div>
                        <Badge
                          variant={option.isCorrect ? "default" : "outline"}
                          className="font-mono"
                        >
                          {option.id}
                        </Badge>
                      </div>
                      <div className="flex-1 prose prose-sm dark:prose-invert max-w-none">
                        <Streamdown
                          remarkPlugins={[remarkMath]}
                          rehypePlugins={[
                            [rehypeKatex, { errorColor: "#dc2626" }],
                          ]}
                        >
                          {option.text}
                        </Streamdown>
                      </div>
                    </div>
                  ),
                )}
                {isEditing && (
                  <p className="text-xs text-muted-foreground mt-2">
                    Click on an option to mark/unmark it as correct
                  </p>
                )}
              </CardContent>
            </Card>
          )}
        </div>

        {question.points && (
          <div className="text-sm font-medium text-muted-foreground shrink-0">
            {question.points} pts
          </div>
        )}
      </div>

      {/* Sub-questions */}
      {question.subQuestions && question.subQuestions.length > 0 && (
        <div className="ml-4 space-y-2 border-l-2 border-muted pl-4">
          {question.subQuestions.map((subQ) => (
            <div
              key={subQ.id}
              className="border-l-2 border-primary/20 pl-4 space-y-2"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex-1 space-y-2">
                  <div className="flex items-center gap-2">
                    <Badge variant="secondary" className="font-mono text-xs">
                      Q{subQ.questionNumber}
                    </Badge>
                    <Badge variant="outline" className="text-xs">
                      {subQ.type || "open"}
                    </Badge>
                  </div>

                  <div className="prose prose-sm dark:prose-invert max-w-none">
                    <Streamdown
                      remarkPlugins={[remarkMath]}
                      rehypePlugins={[[rehypeKatex, { errorColor: "#dc2626" }]]}
                    >
                      {subQ.text}
                    </Streamdown>
                  </div>
                </div>

                {subQ.points && (
                  <div className="text-sm font-medium text-muted-foreground shrink-0">
                    {subQ.points} pts
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
