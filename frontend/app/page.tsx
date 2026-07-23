"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  listDatasets,
  listPrompts,
  listProviders,
  listRuns,
  loadExample,
  type RunSummary,
} from "@/lib/api";

const REGRESSION_DROP_THRESHOLD = 0.05;

function pickHeadlineMetric(run: RunSummary): { name: string; value: number } | null {
  const entries = Object.entries(run.avg_metrics);
  if (entries.length === 0) return null;
  const [name, value] = entries[0];
  return { name, value };
}

export default function Home() {
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [metricName, setMetricName] = useState<string | null>(null);

  const [hasConfiguredProvider, setHasConfiguredProvider] = useState(false);
  const [hasPrompt, setHasPrompt] = useState(false);
  const [hasDataset, setHasDataset] = useState(false);
  const [loadingExample, setLoadingExample] = useState(false);
  const [exampleError, setExampleError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    listRuns()
      .then((data) => {
        if (cancelled) return;
        setRuns(data);
        const firstMetric = data
          .map((r) => Object.keys(r.avg_metrics)[0])
          .find((name) => name !== undefined);
        setMetricName(firstMetric ?? null);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load runs");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    listProviders()
      .then((data) => {
        if (!cancelled) setHasConfiguredProvider(data.some((p) => p.configured));
      })
      .catch(() => {
        if (!cancelled) setHasConfiguredProvider(false);
      });
    listPrompts()
      .then((data) => {
        if (!cancelled) setHasPrompt(data.length > 0);
      })
      .catch(() => {
        if (!cancelled) setHasPrompt(false);
      });
    listDatasets()
      .then((data) => {
        if (!cancelled) setHasDataset(data.length > 0);
      })
      .catch(() => {
        if (!cancelled) setHasDataset(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleLoadExample() {
    setLoadingExample(true);
    setExampleError(null);
    try {
      await loadExample("sentiment");
      setHasPrompt(true);
      setHasDataset(true);
    } catch (err) {
      setExampleError(err instanceof Error ? err.message : "Failed to load example data");
    } finally {
      setLoadingExample(false);
    }
  }

  const availableMetrics = useMemo(() => {
    const names = new Set<string>();
    for (const run of runs) {
      for (const name of Object.keys(run.avg_metrics)) {
        names.add(name);
      }
    }
    return Array.from(names);
  }, [runs]);

  const chartData = useMemo(() => {
    if (!metricName) return [];
    return runs
      .filter((r) => r.status === "completed" && metricName in r.avg_metrics)
      .slice()
      .reverse()
      .map((r) => ({
        id: r.id,
        label: `#${r.id}`,
        value: r.avg_metrics[metricName],
        created_at: r.created_at,
      }));
  }, [runs, metricName]);

  const drops = useMemo(() => {
    const flagged = new Set<number>();
    for (let i = 1; i < chartData.length; i++) {
      if (chartData[i - 1].value - chartData[i].value >= REGRESSION_DROP_THRESHOLD) {
        flagged.add(chartData[i].id);
      }
    }
    return flagged;
  }, [chartData]);

  return (
    <div className="flex flex-1 flex-col gap-6 p-6">
      <div className="flex flex-col gap-2">
        <h1 className="text-2xl font-semibold">bodhirax</h1>
        <p className="max-w-2xl text-sm text-muted-foreground">
          A local-first LLM evaluation studio. Define prompts and datasets, launch runs
          against any configured provider, score outputs with built-in metrics, and track
          quality over time to catch regressions before they ship.
        </p>
      </div>

      {error && <p className="text-sm text-destructive">{error}</p>}

      {runs.length === 0 ? (
        <Card>
          <CardHeader>
            <CardTitle>Get started</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <div className="flex flex-col gap-2">
              <OnboardingStep done={hasConfiguredProvider} href="/settings" label="Connect a provider" />
              <OnboardingStep done={hasPrompt} href="/prompts" label="Create a prompt" />
              <OnboardingStep done={hasDataset} href="/datasets" label="Create a dataset" />
            </div>
            <div className="flex flex-col gap-2">
              <Button onClick={handleLoadExample} disabled={loadingExample} className="self-start">
                {loadingExample ? "Loading..." : "Load example data"}
              </Button>
              {exampleError && <p className="text-sm text-destructive">{exampleError}</p>}
            </div>
          </CardContent>
        </Card>
      ) : (
        <>
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Metric trend</CardTitle>
              {availableMetrics.length > 1 && (
                <select
                  className="h-8 rounded-lg border border-input bg-transparent px-2.5 text-sm dark:bg-input/30"
                  value={metricName ?? ""}
                  onChange={(e) => setMetricName(e.target.value)}
                >
                  {availableMetrics.map((name) => (
                    <option key={name} value={name}>
                      {name}
                    </option>
                  ))}
                </select>
              )}
            </CardHeader>
            <CardContent>
              {chartData.length === 0 ? (
                <p className="text-sm text-muted-foreground">No completed runs yet.</p>
              ) : (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="currentColor" opacity={0.1} />
                      <XAxis dataKey="label" stroke="currentColor" fontSize={12} />
                      <YAxis stroke="currentColor" fontSize={12} />
                      <Tooltip
                        contentStyle={{ background: "var(--card)", border: "1px solid var(--border)" }}
                      />
                      <Line
                        type="monotone"
                        dataKey="value"
                        stroke="var(--primary)"
                        strokeWidth={2}
                        dot={(props: { cx?: number; cy?: number; payload?: { id: number } }) => {
                          const { cx, cy, payload } = props;
                          if (cx === undefined || cy === undefined || !payload) return <></>;
                          const isDrop = drops.has(payload.id);
                          return (
                            <circle
                              key={payload.id}
                              cx={cx}
                              cy={cy}
                              r={isDrop ? 5 : 3}
                              fill={isDrop ? "var(--destructive)" : "var(--primary)"}
                            />
                          );
                        }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recent runs</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col gap-2">
              {runs.slice(0, 10).map((run) => {
                const headline = pickHeadlineMetric(run);
                return (
                  <Link
                    key={run.id}
                    href={`/runs/${run.id}`}
                    className="flex items-center justify-between rounded-lg border border-border px-3 py-2 hover:bg-muted/50"
                  >
                    <div className="flex items-center gap-3">
                      <span className="text-sm font-medium">#{run.id}</span>
                      <span className="text-sm text-muted-foreground">
                        {run.provider}/{run.model}
                      </span>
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
                    </div>
                    {headline && (
                      <span className="text-sm text-muted-foreground">
                        {headline.name}: {headline.value.toFixed(3)}
                      </span>
                    )}
                  </Link>
                );
              })}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}

function OnboardingStep({ done, href, label }: { done: boolean; href: string; label: string }) {
  return (
    <Link href={href} className="flex items-center gap-2 text-sm hover:text-foreground">
      <span className={done ? "text-green-500" : "text-muted-foreground"}>{done ? "✓" : "○"}</span>
      <span className={done ? "text-muted-foreground line-through" : ""}>{label}</span>
    </Link>
  );
}
