"use client";

import { useMemo, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  createPromptVersion,
  type Prompt,
  type PromptVersion,
} from "@/lib/api";

const VARIABLE_PATTERN = /\{\{\s*([a-zA-Z0-9_]+)\s*\}\}/g;

function detectVariables(template: string): string[] {
  const found = new Set<string>();
  for (const match of template.matchAll(VARIABLE_PATTERN)) {
    found.add(match[1]);
  }
  return Array.from(found);
}

export function PromptEditor({
  prompt,
  versions,
  onVersionCreated,
}: {
  prompt: Prompt;
  versions: PromptVersion[];
  onVersionCreated: (version: PromptVersion) => void;
}) {
  const latest = versions[0];
  const [template, setTemplate] = useState(latest?.template ?? "");
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const variables = useMemo(() => detectVariables(template), [template]);

  async function handleSave() {
    setSaving(true);
    setError(null);
    try {
      const version = await createPromptVersion(prompt.id, {
        template,
        variables,
        note: note.trim() ? note.trim() : null,
      });
      onVersionCreated(version);
      setNote("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save version");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-col gap-2">
        <label className="text-sm font-medium" htmlFor="template">
          Template
        </label>
        <textarea
          id="template"
          value={template}
          onChange={(e) => setTemplate(e.target.value)}
          placeholder="Write a {{adjective}} summary of {{topic}}..."
          rows={8}
          className="w-full rounded-lg border border-input bg-transparent px-2.5 py-2 text-sm outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 dark:bg-input/30"
        />
      </div>

      <div className="flex flex-wrap items-center gap-1.5">
        <span className="text-sm text-muted-foreground">Variables:</span>
        {variables.length === 0 ? (
          <span className="text-sm text-muted-foreground">none detected</span>
        ) : (
          variables.map((v) => <Badge key={v} variant="secondary">{v}</Badge>)
        )}
      </div>

      <div className="flex flex-col gap-2">
        <label className="text-sm font-medium" htmlFor="note">
          Version note (optional)
        </label>
        <Input
          id="note"
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="What changed in this version?"
        />
      </div>

      {error && <p className="text-sm text-destructive">{error}</p>}

      <div>
        <Button onClick={handleSave} disabled={saving || !template.trim()}>
          {saving ? "Saving..." : "Save as new version"}
        </Button>
      </div>

      <div className="flex flex-col gap-2">
        <h3 className="text-sm font-medium">Version history</h3>
        {versions.length === 0 ? (
          <p className="text-sm text-muted-foreground">No versions yet.</p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Version</TableHead>
                <TableHead>Variables</TableHead>
                <TableHead>Note</TableHead>
                <TableHead>Created</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {versions.map((v) => (
                <TableRow key={v.id}>
                  <TableCell>v{v.version_number}</TableCell>
                  <TableCell>
                    <div className="flex flex-wrap gap-1">
                      {v.variables.map((name) => (
                        <Badge key={name} variant="outline">
                          {name}
                        </Badge>
                      ))}
                    </div>
                  </TableCell>
                  <TableCell>{v.note ?? "—"}</TableCell>
                  <TableCell>{v.created_at}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </div>
    </div>
  );
}
