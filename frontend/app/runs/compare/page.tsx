"use client";

import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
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
import {
  compareRuns,
  listRuns,
  listTestCases,
  type RunSummary,
  type TestCase,
} from "@/lib/api";

type CompareResult = Awaited<ReturnType<typeof compareRuns>>;

function classificationVariant(classification: string): "default" | "destructive" | "secondary" | "outline" {
  switch (classification) {
    case "improved":
      return "default";
    case "regressed":
      return "destructive";
    case "same":
      return "secondary";
    default:
      return "outline";
  }
}

function classificationClassName(classification: string): string {
  switch (classification) {
    case "improved":
      return "bg-green-500/15 text-green-600 dark:text-green-400";
    case "regressed":
      return "bg-red-500/15 text-red-600 dark:text-red-400";
    case "same":
      return "bg-muted text-muted-foreground";
    default:
      return "";
  }
}

function inputVarsToText(vars: Record<string, unknown>): string {
  return Object.entries(vars)
    .map(([key, value]) => `${key}: ${String(value)}`)
    .join(", ");
}

export default function ComparePage() {
  return (
    <Suspense>
      <ComparePageInner />
    </Suspense>
  );
}

function ComparePageInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const aParam = searchParams.get("a");
  const bParam = searchParams.get("b");

  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [runsError, setRunsError] = useState<string | null>(null);

  const [comparison, setComparison] = useState<CompareResult | null>(null);
  const [testCasesById, setTestCasesById] = useState<Record<number, TestCase>>({});
  const [compareError, setCompareError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let cancelled = false;
    listRuns()
      .then((data) => {
        if (!cancelled) setRuns(data.filter((r) => r.status === "completed"));
      })
      .catch((err) => {
        if (!cancelled) setRunsError(err instanceof Error ? err.message : "Failed to load runs");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const a = aParam ? Number(aParam) : null;
  const b = bParam ? Number(bParam) : null;
  const hasValidPair = a !== null && b !== null && Number.isFinite(a) && Number.isFinite(b);

  useEffect(() => {
    if (!hasValidPair || a === null || b === null) {
      return;
    }

    let cancelled = false;

    const runIdA = a;
    const runIdB = b;

    async function run() {
      setLoading(true);
      setCompareError(null);
      try {
        const data = await compareRuns(runIdA, runIdB);
        if (cancelled) return;
        setComparison(data);
        const runA = runs.find((r) => r.id === runIdA);
        if (runA) {
          const cases = await listTestCases(runA.dataset_id);
          if (!cancelled) {
            setTestCasesById(Object.fromEntries(cases.map((tc) => [tc.id, tc])));
          }
        }
      } catch (err) {
        if (!cancelled) setCompareError(err instanceof Error ? err.message : "Failed to compare runs");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    run();
    return () => {
      cancelled = true;
    };
  }, [aParam, bParam, runs, a, b, hasValidPair]);

  function handleSelect(which: "a" | "b", value: string) {
    const params = new URLSearchParams(searchParams.toString());
    if (value) {
      params.set(which, value);
    } else {
      params.delete(which);
    }
    router.push(`/runs/compare?${params.toString()}`);
  }

  return (
    <div className="flex flex-1 flex-col gap-6 p-6">
      <h1 className="text-2xl font-semibold">Compare runs</h1>

      {runsError && <p className="text-sm text-destructive">{runsError}</p>}

      <div className="grid grid-cols-2 gap-4 max-w-xl">
        <div className="flex flex-col gap-2">
          <label className="text-sm font-medium">Run A</label>
          <select
            className="h-8 rounded-lg border border-input bg-transparent px-2.5 text-sm dark:bg-input/30"
            value={aParam ?? ""}
            onChange={(e) => handleSelect("a", e.target.value)}
          >
            <option value="">Select a run</option>
            {runs.map((r) => (
              <option key={r.id} value={r.id}>
                #{r.id} — {r.provider}/{r.model}
              </option>
            ))}
          </select>
        </div>
        <div className="flex flex-col gap-2">
          <label className="text-sm font-medium">Run B</label>
          <select
            className="h-8 rounded-lg border border-input bg-transparent px-2.5 text-sm dark:bg-input/30"
            value={bParam ?? ""}
            onChange={(e) => handleSelect("b", e.target.value)}
          >
            <option value="">Select a run</option>
            {runs.map((r) => (
              <option key={r.id} value={r.id}>
                #{r.id} — {r.provider}/{r.model}
              </option>
            ))}
          </select>
        </div>
      </div>

      {compareError && <p className="text-sm text-destructive">{compareError}</p>}
      {loading && <p className="text-sm text-muted-foreground">Comparing…</p>}

      {comparison && (
        <Card>
          <CardHeader>
            <CardTitle>
              Run #{comparison.run_a} vs Run #{comparison.run_b}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Input</TableHead>
                  <TableHead>Output A</TableHead>
                  <TableHead>Output B</TableHead>
                  <TableHead>Metrics</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {comparison.cases.map((c) => (
                  <TableRow key={c.test_case_id}>
                    <TableCell className="max-w-[200px] text-xs text-muted-foreground">
                      {testCasesById[c.test_case_id]
                        ? inputVarsToText(testCasesById[c.test_case_id].input_vars)
                        : c.test_case_id}
                    </TableCell>
                    <TableCell className="max-w-[250px] truncate">{c.raw_output_a ?? "—"}</TableCell>
                    <TableCell className="max-w-[250px] truncate">{c.raw_output_b ?? "—"}</TableCell>
                    <TableCell>
                      <div className="flex flex-wrap gap-1">
                        {Object.entries(c.metrics).map(([name, { delta, classification }]) => (
                          <Badge
                            key={name}
                            variant={classificationVariant(classification)}
                            className={classificationClassName(classification)}
                          >
                            {name}: {delta === null ? "—" : delta > 0 ? `+${delta.toFixed(2)}` : delta.toFixed(2)}{" "}
                            ({classification})
                          </Badge>
                        ))}
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            {comparison.cases.length === 0 && (
              <p className="text-sm text-muted-foreground">No shared test cases between these runs.</p>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
