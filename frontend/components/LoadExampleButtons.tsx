"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { loadExample } from "@/lib/api";

const EXAMPLES = ["sentiment", "extraction", "summarization"] as const;

export function LoadExampleButtons({ onLoaded }: { onLoaded: () => void }) {
  const [loadingName, setLoadingName] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleLoad(name: string) {
    setLoadingName(name);
    setError(null);
    try {
      await loadExample(name);
      onLoaded();
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to load ${name} example`);
    } finally {
      setLoadingName(null);
    }
  }

  return (
    <div className="flex flex-col gap-2">
      <p className="text-sm text-muted-foreground">Or load an example to get started:</p>
      <div className="flex flex-wrap gap-2">
        {EXAMPLES.map((name) => (
          <Button
            key={name}
            variant="outline"
            size="sm"
            onClick={() => handleLoad(name)}
            disabled={loadingName !== null}
          >
            {loadingName === name ? "Loading..." : name}
          </Button>
        ))}
      </div>
      {error && <p className="text-sm text-destructive">{error}</p>}
    </div>
  );
}
