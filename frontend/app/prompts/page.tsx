"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { LoadExampleButtons } from "@/components/LoadExampleButtons";
import { PromptEditor } from "@/components/PromptEditor";
import {
  createPrompt,
  listPromptVersions,
  listPrompts,
  type Prompt,
  type PromptVersion,
} from "@/lib/api";

export default function PromptsPage() {
  const [prompts, setPrompts] = useState<Prompt[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [versions, setVersions] = useState<PromptVersion[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [createOpen, setCreateOpen] = useState(false);
  const [newName, setNewName] = useState("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);

  useEffect(() => {
    listPrompts()
      .then((data) => {
        setPrompts(data);
        if (data.length > 0) {
          setSelectedId(data[0].id);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load prompts"))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (selectedId === null) {
      return;
    }
    listPromptVersions(selectedId)
      .then(setVersions)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load versions"));
  }, [selectedId]);

  async function refreshPrompts() {
    const data = await listPrompts();
    setPrompts(data);
  }

  async function handleCreate() {
    setCreating(true);
    setCreateError(null);
    try {
      const prompt = await createPrompt(newName.trim());
      setNewName("");
      setCreateOpen(false);
      await refreshPrompts();
      setSelectedId(prompt.id);
    } catch (err) {
      setCreateError(err instanceof Error ? err.message : "Failed to create prompt");
    } finally {
      setCreating(false);
    }
  }

  const selectedPrompt = prompts.find((p) => p.id === selectedId) ?? null;

  return (
    <div className="flex flex-1 flex-col gap-6 p-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Prompts</h1>
        <Dialog open={createOpen} onOpenChange={setCreateOpen}>
          <DialogTrigger render={<Button>New prompt</Button>} />
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Create prompt</DialogTitle>
            </DialogHeader>
            <Input
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="Prompt name"
            />
            {createError && (
              <p className="text-sm text-destructive">{createError}</p>
            )}
            <DialogFooter>
              <Button
                onClick={handleCreate}
                disabled={creating || !newName.trim()}
              >
                {creating ? "Creating..." : "Create"}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>

      {error && <p className="text-sm text-destructive">{error}</p>}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[300px_1fr]">
        <Card>
          <CardHeader>
            <CardTitle>All prompts</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <p className="text-sm text-muted-foreground">Loading...</p>
            ) : prompts.length === 0 ? (
              <div className="flex flex-col gap-4">
                <p className="text-sm text-muted-foreground">No prompts yet.</p>
                <LoadExampleButtons
                  onLoaded={async () => {
                    const data = await listPrompts();
                    setPrompts(data);
                    if (data.length > 0) {
                      setSelectedId(data[0].id);
                    }
                  }}
                />
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Name</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {prompts.map((p) => (
                    <TableRow
                      key={p.id}
                      data-state={p.id === selectedId ? "selected" : undefined}
                      onClick={() => setSelectedId(p.id)}
                      className="cursor-pointer"
                    >
                      <TableCell>{p.name}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>
              {selectedPrompt ? selectedPrompt.name : "Select a prompt"}
            </CardTitle>
          </CardHeader>
          <CardContent>
            {selectedPrompt ? (
              <PromptEditor
                key={`${selectedPrompt.id}-${versions[0]?.id ?? "none"}`}
                prompt={selectedPrompt}
                versions={versions}
                onVersionCreated={(v) => setVersions((prev) => [v, ...prev])}
              />
            ) : (
              <p className="text-sm text-muted-foreground">
                Choose a prompt from the list, or create a new one.
              </p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
