"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  deleteProviderKey,
  listProviderModels,
  listProviders,
  setProviderKey,
  testProvider,
  type Provider,
} from "@/lib/api";

type TestResult = {
  ok: boolean;
  latency_ms: number | null;
  error: string | null;
};

export default function SettingsPage() {
  const [providers, setProviders] = useState<Provider[]>([]);
  const [ollamaModels, setOllamaModels] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [keyInputs, setKeyInputs] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState<Record<string, boolean>>({});
  const [testing, setTesting] = useState<Record<string, boolean>>({});
  const [testResults, setTestResults] = useState<Record<string, TestResult>>({});

  useEffect(() => {
    listProviders()
      .then(setProviders)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load providers"))
      .finally(() => setLoading(false));

    listProviderModels("ollama")
      .then(setOllamaModels)
      .catch(() => setOllamaModels([]));
  }, []);

  async function refreshProviders() {
    const data = await listProviders();
    setProviders(data);
  }

  async function handleSave(name: string) {
    setSaving((prev) => ({ ...prev, [name]: true }));
    try {
      await setProviderKey(name, keyInputs[name] ?? "");
      setKeyInputs((prev) => ({ ...prev, [name]: "" }));
      await refreshProviders();
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to save key for ${name}`);
    } finally {
      setSaving((prev) => ({ ...prev, [name]: false }));
    }
  }

  async function handleRemove(name: string) {
    setSaving((prev) => ({ ...prev, [name]: true }));
    try {
      await deleteProviderKey(name);
      setTestResults((prev) => {
        const next = { ...prev };
        delete next[name];
        return next;
      });
      await refreshProviders();
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to remove key for ${name}`);
    } finally {
      setSaving((prev) => ({ ...prev, [name]: false }));
    }
  }

  async function handleTest(name: string) {
    setTesting((prev) => ({ ...prev, [name]: true }));
    try {
      const result = await testProvider(name);
      setTestResults((prev) => ({ ...prev, [name]: result }));
    } catch (err) {
      setTestResults((prev) => ({
        ...prev,
        [name]: {
          ok: false,
          latency_ms: null,
          error: err instanceof Error ? err.message : "Test failed",
        },
      }));
    } finally {
      setTesting((prev) => ({ ...prev, [name]: false }));
    }
  }

  return (
    <div className="flex flex-1 flex-col gap-6 p-6">
      <h1 className="text-2xl font-semibold">Settings</h1>

      {error && <p className="text-sm text-destructive">{error}</p>}

      {loading ? (
        <p className="text-sm text-muted-foreground">Loading...</p>
      ) : (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
          {providers.map((provider) => {
            const result = testResults[provider.name];
            return (
              <Card key={provider.name}>
                <CardHeader>
                  <CardTitle>{provider.name}</CardTitle>
                </CardHeader>
                <CardContent className="flex flex-col gap-3">
                  {!provider.needs_key ? (
                    <>
                      {ollamaModels.length > 0 ? (
                        <p className="text-sm text-green-500">
                          Connected — {ollamaModels.length} models available
                        </p>
                      ) : (
                        <p className="text-sm text-destructive">
                          Not reachable — run: ollama serve
                        </p>
                      )}
                      {ollamaModels.length > 0 && (
                        <p className="text-xs text-muted-foreground">
                          {ollamaModels.join(", ")}
                        </p>
                      )}
                    </>
                  ) : provider.configured ? (
                    <>
                      <div className="flex items-center gap-2">
                        <span className="text-sm text-green-500">Configured</span>
                      </div>
                      <div className="flex gap-2">
                        <Button
                          variant="outline"
                          onClick={() => handleTest(provider.name)}
                          disabled={testing[provider.name]}
                        >
                          {testing[provider.name] ? "Testing..." : "Test connection"}
                        </Button>
                        <Button
                          variant="outline"
                          onClick={() => handleRemove(provider.name)}
                          disabled={saving[provider.name]}
                        >
                          Remove
                        </Button>
                      </div>
                      {result && (
                        <p
                          className={
                            result.ok ? "text-sm text-green-500" : "text-sm text-destructive"
                          }
                        >
                          {result.ok ? `OK — ${result.latency_ms}ms` : result.error}
                        </p>
                      )}
                    </>
                  ) : (
                    <div className="flex gap-2">
                      <Input
                        type="password"
                        value={keyInputs[provider.name] ?? ""}
                        onChange={(e) =>
                          setKeyInputs((prev) => ({ ...prev, [provider.name]: e.target.value }))
                        }
                        placeholder="API key"
                      />
                      <Button
                        onClick={() => handleSave(provider.name)}
                        disabled={saving[provider.name] || !keyInputs[provider.name]?.trim()}
                      >
                        Save
                      </Button>
                    </div>
                  )}
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
