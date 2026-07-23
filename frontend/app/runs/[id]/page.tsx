"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { LogStream, type RunStreamEvent } from "@/components/LogStream";
import { getRun, listTestCases, type Run, type TestCase } from "@/lib/api";

const POLL_INTERVAL_MS = 2000;
const ACTIVE_STATUSES = new Set(["pending", "running"]);

function describeRunError(message: string): string {
  const lower = message.toLowerCase();
  if (lower.includes("connection refused") || lower.includes("ollama")) {
    return "Ollama is not running. Start it with: ollama serve — then pull a model with: ollama pull <model>";
  }
  if (lower.includes("401") || lower.includes("unauthorized") || lower.includes("permissionerror")) {
    return "API key rejected. Check your key at /settings";
  }
  if (lower.includes("429") || lower.includes("ratelimiterror")) {
    return "Rate limit hit. Wait a moment and retry, or switch to a different provider.";
  }
  return message;
}

export default function RunDetailPage() {
  const params = useParams<{ id: string }>();
  const runId = Number(params.id);

  const [run, setRun] = useState<Run | null>(null);
  const [testCases, setTestCases] = useState<TestCase[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [liveEvents, setLiveEvents] = useState<RunStreamEvent[]>([]);

  useEffect(() => {
    let cancelled = false;

    getRun(runId)
      .then((data) => {
        if (!cancelled) setRun(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load run");
      });

    return () => {
      cancelled = true;
    };
  }, [runId]);

  const datasetId = run?.dataset_id ?? null;

  useEffect(() => {
    if (datasetId === null) {
      return;
    }
    listTestCases(datasetId)
      .then(setTestCases)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load test cases"));
  }, [datasetId]);

  const status = run?.status ?? null;

  useEffect(() => {
    if (status === null || !ACTIVE_STATUSES.has(status)) {
      return;
    }

    let cancelled = false;
    const interval = setInterval(() => {
      getRun(runId)
        .then((data) => {
          if (!cancelled) setRun(data);
        })
        .catch((err) => {
          if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load run");
        });
    }, POLL_INTERVAL_MS);

    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, [runId, status]);

  const isActive = status !== null && ACTIVE_STATUSES.has(status);
  const lastEvent = liveEvents[liveEvents.length - 1];
  const summary = lastEvent?.type === "run_completed" ? lastEvent.summary : null;

  const avgMetrics = summary?.avg_metrics ?? computeAvgMetrics(run);
  const errorCount = summary?.error_count ?? (run ? run.results.filter((r) => r.error !== null).length : 0);
  const totalLatencyMs =
    summary?.total_latency_ms ?? (run ? sumLatency(run) : 0);
  const passRate = run && run.results.length > 0 ? 1 - errorCount / run.results.length : null;

  return (
    <div className="flex flex-1 flex-col gap-6 p-6">
      <h1 className="text-2xl font-semibold">Run #{runId}</h1>

      {error && <p className="text-sm text-destructive">{error}</p>}

      {run && (run.status === "failed" || run.error !== null) && (
        <div className="rounded-lg bg-destructive p-4 text-white">
          {describeRunError(run.error ?? "Run failed.")}
        </div>
      )}

      {run && (
        <>
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>
                {run.provider} / {run.model}
              </CardTitle>
              <Badge
                variant={
                  run.status === "completed"
                    ? "default"
                    : run.status === "failed"
                      ? "destructive"
                      : "secondary"
                }
              >
                {run.status}
              </Badge>
            </CardHeader>
            <CardContent className="flex flex-col gap-4">
              {run.error && <p className="text-sm text-destructive">{run.error}</p>}
              {isActive && (
                <LogStream
                  streamUrl={`/api/runs/${runId}/stream`}
                  onEvent={(event) => setLiveEvents((prev) => [...prev, event])}
                />
              )}
            </CardContent>
          </Card>

          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            {Object.entries(avgMetrics).map(([name, value]) => (
              <Card key={name}>
                <CardHeader>
                  <CardTitle className="text-sm text-muted-foreground">{name}</CardTitle>
                </CardHeader>
                <CardContent className="text-2xl font-semibold">{value.toFixed(2)}</CardContent>
              </Card>
            ))}
            <Card>
              <CardHeader>
                <CardTitle className="text-sm text-muted-foreground">Errors</CardTitle>
              </CardHeader>
              <CardContent className="text-2xl font-semibold">{errorCount}</CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm text-muted-foreground">Total latency</CardTitle>
              </CardHeader>
              <CardContent className="text-2xl font-semibold">{totalLatencyMs}ms</CardContent>
            </Card>
            {passRate !== null && (
              <Card>
                <CardHeader>
                  <CardTitle className="text-sm text-muted-foreground">Pass rate</CardTitle>
                </CardHeader>
                <CardContent className="text-2xl font-semibold">
                  {(passRate * 100).toFixed(0)}%
                </CardContent>
              </Card>
            )}
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Results</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Test case</TableHead>
                    <TableHead>Input</TableHead>
                    <TableHead>Output</TableHead>
                    <TableHead>Metrics</TableHead>
                    <TableHead>Latency</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {run.results.map((result) => (
                    <TableRow key={result.id}>
                      <TableCell>{result.test_case_id}</TableCell>
                      <TableCell className="max-w-[200px] truncate text-muted-foreground">
                        {findInputVarsSummary(testCases, result.test_case_id)}
                      </TableCell>
                      <TableCell className="max-w-[300px] truncate">
                        {result.error ? (
                          <span className="text-destructive">{result.error}</span>
                        ) : (
                          result.raw_output
                        )}
                      </TableCell>
                      <TableCell>
                        <div className="flex flex-wrap gap-1">
                          {Object.entries(result.metrics).map(([name, score]) => (
                            <Badge key={name} variant="outline">
                              {name}: {score.toFixed(2)}
                            </Badge>
                          ))}
                        </div>
                      </TableCell>
                      <TableCell>{result.latency_ms ?? "—"} ms</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}

function computeAvgMetrics(run: Run | null): Record<string, number> {
  if (!run) return {};
  const totals: Record<string, number[]> = {};
  for (const result of run.results) {
    if (result.error !== null) continue;
    for (const [name, score] of Object.entries(result.metrics)) {
      totals[name] = totals[name] ? [...totals[name], score] : [score];
    }
  }
  return Object.fromEntries(
    Object.entries(totals).map(([name, scores]) => [name, scores.reduce((a, b) => a + b, 0) / scores.length])
  );
}

function sumLatency(run: Run): number {
  return run.results.reduce((sum, r) => sum + (r.latency_ms ?? 0), 0);
}

function findInputVarsSummary(testCases: TestCase[], testCaseId: number): string {
  const testCase = testCases.find((tc) => tc.id === testCaseId);
  if (!testCase) return "—";
  return Object.entries(testCase.input_vars)
    .map(([key, value]) => `${key}: ${String(value)}`)
    .join(", ");
}
