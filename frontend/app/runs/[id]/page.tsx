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
import { getRun, type Run } from "@/lib/api";

export default function RunDetailPage() {
  const params = useParams<{ id: string }>();
  const runId = Number(params.id);

  const [run, setRun] = useState<Run | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function poll() {
      try {
        const data = await getRun(runId);
        if (cancelled) return;
        setRun(data);
        if (data.status === "pending" || data.status === "running") {
          setTimeout(poll, 1000);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load run");
        }
      }
    }

    poll();
    return () => {
      cancelled = true;
    };
  }, [runId]);

  return (
    <div className="flex flex-1 flex-col gap-6 p-6">
      <h1 className="text-2xl font-semibold">Run #{runId}</h1>

      {error && <p className="text-sm text-destructive">{error}</p>}

      {run && (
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
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Test case</TableHead>
                  <TableHead>Output</TableHead>
                  <TableHead>Metrics</TableHead>
                  <TableHead>Latency</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {run.results.map((result) => (
                  <TableRow key={result.id}>
                    <TableCell>{result.test_case_id}</TableCell>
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
      )}
    </div>
  );
}
