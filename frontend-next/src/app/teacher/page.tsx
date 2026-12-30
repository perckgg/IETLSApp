"use client";

import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { FileDown, GraduationCap, Loader2, Send, Users, BookOpen, AlertTriangle, Trash2 } from "lucide-react";
import { runtimeApiClient } from "@/lib/api/runtime";
import { downloadBlob } from "@/lib/download";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Notice } from "@/components/ui/notice";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

export default function TeacherPage() {
  const [selectedArticleId, setSelectedArticleId] = useState("");
  const [selectedStudentId, setSelectedStudentId] = useState("all");
  const [assignMessage, setAssignMessage] = useState<string | null>(null);

  const classQuery = useQuery({
    queryKey: ["teacher-class-progress"],
    queryFn: () => runtimeApiClient().getTeacherClassProgress(),
    retry: false,
  });

  const articlesQuery = useQuery({
    queryKey: ["articles"],
    queryFn: () => runtimeApiClient().listArticles(),
  });

  const assignmentsQuery = useQuery({
    queryKey: ["teacher-assignments"],
    queryFn: () => runtimeApiClient().listTeacherAssignments(),
    enabled: Boolean(classQuery.data),
  });

  const assignMutation = useMutation({
    mutationFn: () =>
      runtimeApiClient().assignArticle(selectedArticleId, {
        student_id: selectedStudentId === "all" ? null : selectedStudentId,
      }),
    onSuccess: () => {
      setAssignMessage("Article assigned to classroom.");
      void classQuery.refetch();
      void assignmentsQuery.refetch();
    },
  });

  const unassignMutation = useMutation({
    mutationFn: (assignmentId: string) => runtimeApiClient().deleteTeacherAssignment(assignmentId),
    onSuccess: () => {
      setAssignMessage("Assignment removed.");
      void classQuery.refetch();
      void assignmentsQuery.refetch();
    },
  });

  const reportMutation = useMutation({
    mutationFn: () => runtimeApiClient().exportTeacherProgressReportPdf(),
    onSuccess: ({ blob, filename }) => {
      downloadBlob(blob, filename);
    },
  });

  const data = classQuery.data;
  const articles = articlesQuery.data ?? [];
  const assignments = assignmentsQuery.data ?? [];
  const studentNameById = new Map(data?.students.map((st) => [st.student_id, st.display_name]) ?? []);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 border-b pb-5 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-semibold text-primary">Classroom Management</p>
          <h1 className="mt-1 text-3xl font-bold tracking-tight flex items-center gap-2">
            <GraduationCap className="size-7 text-primary" />
            Teacher Dashboard
          </h1>
        </div>
        <Button
          type="button"
          variant="outline"
          disabled={reportMutation.isPending || !data}
          onClick={() => reportMutation.mutate()}
          className="font-bold gap-2"
        >
          {reportMutation.isPending ? <Loader2 className="size-4 animate-spin" /> : <FileDown className="size-4" />}
          Export Class PDF Report
        </Button>
      </div>

      {classQuery.error ? (
        <Notice
          tone="error"
          message={
            classQuery.error instanceof Error
              ? classQuery.error.message
              : "Teacher access required."
          }
        />
      ) : null}
      {assignMutation.error ? (
        <Notice tone="error" message={(assignMutation.error as Error).message} />
      ) : null}
      {unassignMutation.error ? (
        <Notice tone="error" message={(unassignMutation.error as Error).message} />
      ) : null}
      {assignMessage ? <Notice tone="success" message={assignMessage} /> : null}

      {data ? (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <Card>
              <CardContent className="pt-6 flex items-center justify-between">
                <div>
                  <p className="text-xs font-bold uppercase text-muted-foreground">Students</p>
                  <p className="mt-1 text-3xl font-extrabold">{data.total_students}</p>
                </div>
                <Users className="size-8 text-primary/70" />
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-6 flex items-center justify-between">
                <div>
                  <p className="text-xs font-bold uppercase text-muted-foreground">Assigned Readings</p>
                  <p className="mt-1 text-3xl font-extrabold">{data.total_assigned_articles}</p>
                </div>
                <BookOpen className="size-8 text-primary/70" />
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-6 flex items-center justify-between">
                <div>
                  <p className="text-xs font-bold uppercase text-muted-foreground">Class Tricky Words</p>
                  <p className="mt-1 text-3xl font-extrabold">{data.hardest_words.length}</p>
                </div>
                <AlertTriangle className="size-8 text-amber-500/80" />
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Assign Reading Article</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
                <Select value={selectedArticleId} onValueChange={setSelectedArticleId}>
                  <SelectTrigger className="sm:flex-1">
                    <SelectValue placeholder="Choose article from your library..." />
                  </SelectTrigger>
                  <SelectContent>
                    {articles.map((art) => (
                      <SelectItem key={art.id} value={art.id}>
                        {art.title}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <Select value={selectedStudentId} onValueChange={setSelectedStudentId}>
                  <SelectTrigger className="sm:w-56">
                    <SelectValue placeholder="Target student" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">Entire Class</SelectItem>
                    {data.students.map((st) => (
                      <SelectItem key={st.student_id} value={st.student_id}>
                        {st.display_name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <Button
                  type="button"
                  disabled={!selectedArticleId || assignMutation.isPending}
                  onClick={() => {
                    setAssignMessage(null);
                    assignMutation.mutate();
                  }}
                  className="font-bold gap-2"
                >
                  {assignMutation.isPending ? <Loader2 className="size-4 animate-spin" /> : <Send className="size-4" />}
                  Assign
                </Button>
              </div>

              {assignments.length > 0 && (
                <div className="border-t pt-4 space-y-2">
                  <p className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                    Active Assignments ({assignments.length})
                  </p>
                  <div className="divide-y rounded-lg border">
                    {assignments.map((item) => (
                      <div key={item.id} className="flex items-center justify-between gap-3 px-3 py-2 text-sm">
                        <div className="min-w-0">
                          <span className="font-bold block truncate">{item.article_title}</span>
                          <span className="text-xs text-muted-foreground">
                            Target: {item.student_id ? (studentNameById.get(item.student_id) ?? "Student") : "Entire Class"}
                          </span>
                        </div>
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          disabled={unassignMutation.isPending}
                          onClick={() => unassignMutation.mutate(item.id)}
                          aria-label={`Remove assignment ${item.article_title}`}
                          className="size-8 text-muted-foreground hover:text-destructive"
                        >
                          <Trash2 className="size-4" />
                        </Button>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          <div className="grid gap-6 lg:grid-cols-[1.4fr_0.9fr]">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Student Progress</CardTitle>
              </CardHeader>
              <CardContent className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b text-left text-xs font-bold uppercase text-muted-foreground">
                      <th className="py-2 pr-4">Student</th>
                      <th className="py-2 pr-4">Target</th>
                      <th className="py-2 pr-4">Articles</th>
                      <th className="py-2 pr-4">Vocab</th>
                      <th className="py-2">Streak</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {data.students.map((student) => (
                      <tr key={student.student_id}>
                        <td className="py-3 pr-4 font-bold">{student.display_name}</td>
                        <td className="py-3 pr-4">{student.target_band}</td>
                        <td className="py-3 pr-4">
                          {student.articles_count} ({student.completed_articles_count} done)
                        </td>
                        <td className="py-3 pr-4">
                          {student.saved_words_count} ({student.mastered_words_count} mastered)
                        </td>
                        <td className="py-3">
                          <Badge variant="secondary">{student.streak}d</Badge>
                        </td>
                      </tr>
                    ))}
                    {data.students.length === 0 && (
                      <tr>
                        <td colSpan={5} className="py-8 text-center text-muted-foreground">
                          No students registered yet.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Hardest Vocabulary Across Class</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2.5">
                {data.hardest_words.length > 0 ? (
                  data.hardest_words.map((item) => (
                    <div
                      key={item.word_or_phrase}
                      className="flex items-center justify-between rounded-lg border px-3 py-2 text-sm"
                    >
                      <span className="font-bold">{item.word_or_phrase}</span>
                      <div className="flex items-center gap-2 text-xs text-muted-foreground">
                        <span>{item.learners_count} learners</span>
                        <Badge variant="outline">Diff {item.avg_difficulty}/5</Badge>
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="py-6 text-center text-sm text-muted-foreground">
                    No active class vocabulary challenges yet.
                  </p>
                )}
              </CardContent>
            </Card>
          </div>
        </>
      ) : null}
    </div>
  );
}
