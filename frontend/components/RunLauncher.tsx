"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  createRun,
  listDatasets,
  listProviderModels,
  listProviders,
  listPromptVersions,
  listPrompts,
  type Dataset,
  type Prompt,
  type PromptVersion,
  type Provider,
} from "@/lib/api";

const AVAILABLE_METRICS = ["exact", "fuzzy", "embedding", "llm_judge"] as const;

export function RunLauncher() {
  const router = useRouter();

  const [prompts, setPrompts] = useState<Prompt[]>([]);
  const [selectedPromptId, setSelectedPromptId] = useState<number | null>(null);
  const [versions, setVersions] = useState<PromptVersion[]>([]);
  const [selectedVersionId, setSelectedVersionId] = useState<number | null>(null);

  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState<number | null>(null);

  const [providers, setProviders] = useState<Provider[]>([]);
  const [selectedProvider, setSelectedProvider] = useState<string>("");
  const [models, setModels] = useState<string[]>([]);
  const [selectedModel, setSelectedModel] = useState<string>("");
  const [modelsError, setModelsError] = useState<string | null>(null);

  const [temperature, setTemperature] = useState("0.7");
  const [maxTokens, setMaxTokens] = useState("256");
  const [enabledMetrics, setEnabledMetrics] = useState<string[]>(["exact"]);

  const [launching, setLaunching] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listPrompts().then(setPrompts).catch((err) => setError(err.message));
    listDatasets().then(setDatasets).catch((err) => setError(err.message));
    listProviders().then(setProviders).catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    if (selectedPromptId === null) {
      return;
    }
    listPromptVersions(selectedPromptId)
      .then((data) => {
        setVersions(data);
        setSelectedVersionId(data[0]?.id ?? null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load versions"));
  }, [selectedPromptId]);

  useEffect(() => {
    if (!selectedProvider) {
      return;
    }
    listProviderModels(selectedProvider)
      .then((data) => {
        setModels(data);
        setSelectedModel(data[0] ?? "");
        setModelsError(null);
      })
      .catch((err) => {
        setModels([]);
        setSelectedModel("");
        setModelsError(err instanceof Error ? err.message : "Failed to load models");
      });
  }, [selectedProvider]);

  function handlePromptChange(value: string) {
    const promptId = value ? Number(value) : null;
    setSelectedPromptId(promptId);
    if (promptId === null) {
      setVersions([]);
      setSelectedVersionId(null);
    }
  }

  function handleProviderChange(value: string) {
    setSelectedProvider(value);
    if (!value) {
      setModels([]);
      setSelectedModel("");
      setModelsError(null);
    }
  }

  function toggleMetric(metric: string) {
    setEnabledMetrics((prev) =>
      prev.includes(metric) ? prev.filter((m) => m !== metric) : [...prev, metric]
    );
  }

  async function handleLaunch() {
    if (selectedVersionId === null || selectedDatasetId === null || !selectedProvider || !selectedModel) {
      setError("Select a prompt version, dataset, provider, and model");
      return;
    }
    setLaunching(true);
    setError(null);
    try {
      const { run_id } = await createRun({
        prompt_version_id: selectedVersionId,
        dataset_id: selectedDatasetId,
        provider: selectedProvider,
        model: selectedModel,
        params: {
          temperature: parseFloat(temperature),
          max_tokens: parseInt(maxTokens, 10),
        },
        metrics: enabledMetrics,
      });
      router.push(`/runs/${run_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start run");
    } finally {
      setLaunching(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-col gap-2">
        <label className="text-sm font-medium">Prompt</label>
        <select
          className="h-8 rounded-lg border border-input bg-transparent px-2.5 text-sm dark:bg-input/30"
          value={selectedPromptId ?? ""}
          onChange={(e) => handlePromptChange(e.target.value)}
        >
          <option value="">Select a prompt</option>
          {prompts.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
      </div>

      <div className="flex flex-col gap-2">
        <label className="text-sm font-medium">Prompt version</label>
        <select
          className="h-8 rounded-lg border border-input bg-transparent px-2.5 text-sm dark:bg-input/30"
          value={selectedVersionId ?? ""}
          onChange={(e) => setSelectedVersionId(e.target.value ? Number(e.target.value) : null)}
          disabled={versions.length === 0}
        >
          <option value="">Select a version</option>
          {versions.map((v) => (
            <option key={v.id} value={v.id}>
              v{v.version_number}
              {v.note ? ` — ${v.note}` : ""}
            </option>
          ))}
        </select>
      </div>

      <div className="flex flex-col gap-2">
        <label className="text-sm font-medium">Dataset</label>
        <select
          className="h-8 rounded-lg border border-input bg-transparent px-2.5 text-sm dark:bg-input/30"
          value={selectedDatasetId ?? ""}
          onChange={(e) => setSelectedDatasetId(e.target.value ? Number(e.target.value) : null)}
        >
          <option value="">Select a dataset</option>
          {datasets.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </select>
      </div>

      <div className="flex flex-col gap-2">
        <label className="text-sm font-medium">Provider</label>
        <select
          className="h-8 rounded-lg border border-input bg-transparent px-2.5 text-sm dark:bg-input/30"
          value={selectedProvider}
          onChange={(e) => handleProviderChange(e.target.value)}
        >
          <option value="">Select a provider</option>
          {providers.map((p) => (
            <option key={p.name} value={p.name} disabled={p.needs_key && !p.configured}>
              {p.name}
              {p.needs_key && !p.configured ? " (no key configured)" : ""}
            </option>
          ))}
        </select>
      </div>

      <div className="flex flex-col gap-2">
        <label className="text-sm font-medium">Model</label>
        <select
          className="h-8 rounded-lg border border-input bg-transparent px-2.5 text-sm dark:bg-input/30"
          value={selectedModel}
          onChange={(e) => setSelectedModel(e.target.value)}
          disabled={!selectedProvider || models.length === 0}
        >
          <option value="">Select a model</option>
          {models.map((m) => (
            <option key={m} value={m}>
              {m}
            </option>
          ))}
        </select>
        {modelsError && <p className="text-sm text-destructive">{modelsError}</p>}
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="flex flex-col gap-2">
          <label className="text-sm font-medium">Temperature</label>
          <Input
            type="number"
            step="0.1"
            value={temperature}
            onChange={(e) => setTemperature(e.target.value)}
          />
        </div>
        <div className="flex flex-col gap-2">
          <label className="text-sm font-medium">Max tokens</label>
          <Input
            type="number"
            value={maxTokens}
            onChange={(e) => setMaxTokens(e.target.value)}
          />
        </div>
      </div>

      <div className="flex flex-col gap-2">
        <label className="text-sm font-medium">Metrics</label>
        <div className="flex flex-wrap gap-2">
          {AVAILABLE_METRICS.map((metric) => (
            <label
              key={metric}
              className="flex items-center gap-1.5 rounded-lg border border-input px-2.5 py-1 text-sm"
            >
              <input
                type="checkbox"
                checked={enabledMetrics.includes(metric)}
                onChange={() => toggleMetric(metric)}
              />
              {metric}
            </label>
          ))}
        </div>
      </div>

      {error && <p className="text-sm text-destructive">{error}</p>}

      <div>
        <Button onClick={handleLaunch} disabled={launching}>
          {launching ? "Starting..." : "Start run"}
        </Button>
      </div>
    </div>
  );
}
