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
import { DatasetTable } from "@/components/DatasetTable";
import { LoadExampleButtons } from "@/components/LoadExampleButtons";
import {
  createDataset,
  listDatasets,
  listTestCases,
  type Dataset,
  type TestCase,
} from "@/lib/api";

export default function DatasetsPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [testCases, setTestCases] = useState<TestCase[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [createOpen, setCreateOpen] = useState(false);
  const [newName, setNewName] = useState("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);

  useEffect(() => {
    listDatasets()
      .then((data) => {
        setDatasets(data);
        if (data.length > 0) {
          setSelectedId(data[0].id);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load datasets"))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (selectedId === null) {
      return;
    }
    listTestCases(selectedId)
      .then(setTestCases)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load test cases"));
  }, [selectedId]);

  async function refreshDatasets() {
    const data = await listDatasets();
    setDatasets(data);
  }

  async function handleCreate() {
    setCreating(true);
    setCreateError(null);
    try {
      const dataset = await createDataset(newName.trim());
      setNewName("");
      setCreateOpen(false);
      await refreshDatasets();
      setSelectedId(dataset.id);
    } catch (err) {
      setCreateError(err instanceof Error ? err.message : "Failed to create dataset");
    } finally {
      setCreating(false);
    }
  }

  const selectedDataset = datasets.find((d) => d.id === selectedId) ?? null;

  return (
    <div className="flex flex-1 flex-col gap-6 p-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Datasets</h1>
        <Dialog open={createOpen} onOpenChange={setCreateOpen}>
          <DialogTrigger render={<Button>New dataset</Button>} />
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Create dataset</DialogTitle>
            </DialogHeader>
            <Input
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="Dataset name"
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
            <CardTitle>All datasets</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <p className="text-sm text-muted-foreground">Loading...</p>
            ) : datasets.length === 0 ? (
              <div className="flex flex-col gap-4">
                <p className="text-sm text-muted-foreground">No datasets yet.</p>
                <LoadExampleButtons
                  onLoaded={async () => {
                    const data = await listDatasets();
                    setDatasets(data);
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
                  {datasets.map((d) => (
                    <TableRow
                      key={d.id}
                      data-state={d.id === selectedId ? "selected" : undefined}
                      onClick={() => setSelectedId(d.id)}
                      className="cursor-pointer"
                    >
                      <TableCell>{d.name}</TableCell>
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
              {selectedDataset ? selectedDataset.name : "Select a dataset"}
            </CardTitle>
          </CardHeader>
          <CardContent>
            {selectedDataset ? (
              <DatasetTable
                dataset={selectedDataset}
                testCases={testCases}
                onTestCaseAdded={(tc) => setTestCases((prev) => [...prev, tc])}
                onTestCaseDeleted={(caseId) =>
                  setTestCases((prev) => prev.filter((tc) => tc.id !== caseId))
                }
              />
            ) : (
              <p className="text-sm text-muted-foreground">
                Choose a dataset from the list, or create a new one.
              </p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
