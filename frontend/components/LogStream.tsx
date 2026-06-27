"use client";

import { useEffect, useRef, useState } from "react";

type RunStartedEvent = { type: "run_started"; total_cases: number };
type CaseCompleteEvent = {
  type: "case_complete";
  test_case_id: number;
  metrics: Record<string, number>;
  latency_ms: number;
  cached: boolean;
};
type CaseErrorEvent = { type: "case_error"; test_case_id: number; error: string };
type RunCompletedEvent = {
  type: "run_completed";
  summary: { avg_metrics: Record<string, number>; error_count: number; total_latency_ms: number };
};

export type RunStreamEvent = RunStartedEvent | CaseCompleteEvent | CaseErrorEvent | RunCompletedEvent;

interface LogStreamProps {
  streamUrl: string;
  onEvent: (event: RunStreamEvent) => void;
}

export function LogStream({ streamUrl, onEvent }: LogStreamProps) {
  const [lines, setLines] = useState<string[]>([]);
  const onEventRef = useRef(onEvent);

  useEffect(() => {
    onEventRef.current = onEvent;
  }, [onEvent]);

  useEffect(() => {
    const source = new EventSource(streamUrl);

    source.onmessage = (message) => {
      const event = JSON.parse(message.data) as RunStreamEvent;
      onEventRef.current(event);
      setLines((prev) => [...prev, describeEvent(event)]);
      if (event.type === "run_completed") {
        source.close();
      }
    };

    source.onerror = () => {
      source.close();
    };

    return () => {
      source.close();
    };
  }, [streamUrl]);

  if (lines.length === 0) {
    return null;
  }

  return (
    <div className="flex flex-col gap-1 rounded-lg border border-input bg-muted/30 p-3 font-mono text-xs">
      {lines.map((line, i) => (
        <div key={i} className="text-muted-foreground">
          {line}
        </div>
      ))}
    </div>
  );
}

function describeEvent(event: RunStreamEvent): string {
  switch (event.type) {
    case "run_started":
      return `Run started — ${event.total_cases} test case${event.total_cases === 1 ? "" : "s"}`;
    case "case_complete":
      return `Case ${event.test_case_id} complete (${event.latency_ms}ms${event.cached ? ", cached" : ""})`;
    case "case_error":
      return `Case ${event.test_case_id} failed: ${event.error}`;
    case "run_completed":
      return `Run completed — ${event.summary.error_count} error(s), ${event.summary.total_latency_ms}ms total`;
  }
}
