const API_BASE = "";

export type Prompt = {
  id: number;
  name: string;
  created_at: string;
};

export type PromptVersion = {
  id: number;
  prompt_id: number;
  version_number: number;
  template: string;
  variables: string[];
  created_at: string;
  note: string | null;
};

export type Dataset = {
  id: number;
  name: string;
  created_at: string;
};

export type TestCase = {
  id: number;
  dataset_id: number;
  input_vars: Record<string, unknown>;
  expected_output: string | null;
  created_at?: string;
};

export type RunStatus = "pending" | "running" | "completed" | "failed" | string;

export type RunSummary = {
  id: number;
  prompt_version_id: number;
  dataset_id: number;
  provider: string;
  model: string;
  status: RunStatus;
  created_at: string;
  completed_at: string | null;
  error: string | null;
  avg_metrics: Record<string, number>;
  error_count: number;
  total_latency_ms: number;
};

export type Result = {
  id: number;
  run_id: number;
  test_case_id: number;
  raw_output: string | null;
  metrics: Record<string, number>;
  latency_ms: number | null;
  cached: number;
  error: string | null;
};

export type Run = {
  id: number;
  prompt_version_id: number;
  dataset_id: number;
  provider: string;
  model: string;
  params: Record<string, unknown>;
  status: RunStatus;
  created_at: string;
  completed_at: string | null;
  error: string | null;
  results: Result[];
};

export type Provider = {
  name: string;
  needs_key: boolean;
  configured: boolean;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });
  if (!res.ok) {
    const detail = await res.text().catch(() => "");
    throw new Error(`${res.status} ${res.statusText}: ${detail}`);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export function listPrompts(): Promise<Prompt[]> {
  return request("/api/prompts");
}

export function createPrompt(name: string): Promise<Prompt> {
  return request("/api/prompts", {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}

export function listPromptVersions(promptId: number): Promise<PromptVersion[]> {
  return request(`/api/prompts/${promptId}/versions`);
}

export function createPromptVersion(
  promptId: number,
  body: { template: string; variables?: string[]; note?: string | null }
): Promise<PromptVersion> {
  return request(`/api/prompts/${promptId}/versions`, {
    method: "POST",
    body: JSON.stringify({ variables: [], note: null, ...body }),
  });
}

export function listDatasets(): Promise<Dataset[]> {
  return request("/api/datasets");
}

export function createDataset(name: string): Promise<Dataset> {
  return request("/api/datasets", {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}

export function listTestCases(datasetId: number): Promise<TestCase[]> {
  return request(`/api/datasets/${datasetId}/cases`);
}

export function createTestCase(
  datasetId: number,
  body: { input_vars: Record<string, unknown>; expected_output?: string | null }
): Promise<TestCase> {
  return request(`/api/datasets/${datasetId}/cases`, {
    method: "POST",
    body: JSON.stringify({ expected_output: null, ...body }),
  });
}

export function deleteTestCase(datasetId: number, caseId: number): Promise<void> {
  return request(`/api/datasets/${datasetId}/cases/${caseId}`, {
    method: "DELETE",
  });
}

export function listRuns(): Promise<RunSummary[]> {
  return request("/api/runs");
}

export function getRun(runId: number): Promise<Run> {
  return request(`/api/runs/${runId}`);
}

export function createRun(body: {
  prompt_version_id: number;
  dataset_id: number;
  provider: string;
  model: string;
  params?: Record<string, unknown>;
  metrics: string[];
}): Promise<{ run_id: number }> {
  return request("/api/runs", {
    method: "POST",
    body: JSON.stringify({ params: {}, ...body }),
  });
}

export function compareRuns(a: number, b: number): Promise<{
  run_a: number;
  run_b: number;
  cases: Array<{
    test_case_id: number;
    raw_output_a: string | null;
    raw_output_b: string | null;
    metrics: Record<string, { delta: number | null; classification: string }>;
  }>;
}> {
  return request(`/api/runs/compare?a=${a}&b=${b}`);
}

export function listProviders(): Promise<Provider[]> {
  return request("/api/providers");
}

export function setProviderKey(name: string, key: string): Promise<{ name: string; configured: boolean }> {
  return request(`/api/providers/${name}/key`, {
    method: "POST",
    body: JSON.stringify({ key }),
  });
}

export function listProviderModels(name: string): Promise<string[]> {
  return request(`/api/providers/${name}/models`);
}

export function deleteProviderKey(name: string): Promise<{ name: string; configured: boolean }> {
  return request(`/api/providers/${name}/key`, {
    method: "DELETE",
  });
}

export function testProvider(name: string): Promise<{ ok: boolean; latency_ms: number | null; error: string | null }> {
  return request(`/api/providers/${name}/test`, {
    method: "POST",
  });
}

export function listExamples(): Promise<string[]> {
  return request("/api/examples");
}

export function loadExample(name: string): Promise<{
  prompt_id: number;
  prompt_version_id: number;
  dataset_id: number;
}> {
  return request(`/api/examples/${name}/load`, {
    method: "POST",
  });
}
