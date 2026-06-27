"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  createTestCase,
  deleteTestCase,
  type Dataset,
  type TestCase,
} from "@/lib/api";

type KeyValuePair = { key: string; value: string };

function inputVarsToPairs(vars: Record<string, unknown>): KeyValuePair[] {
  return Object.entries(vars).map(([key, value]) => ({ key, value: String(value) }));
}

export function DatasetTable({
  dataset,
  testCases,
  onTestCaseAdded,
  onTestCaseDeleted,
}: {
  dataset: Dataset;
  testCases: TestCase[];
  onTestCaseAdded: (testCase: TestCase) => void;
  onTestCaseDeleted: (caseId: number) => void;
}) {
  const [pairs, setPairs] = useState<KeyValuePair[]>([{ key: "", value: "" }]);
  const [expectedOutput, setExpectedOutput] = useState("");
  const [adding, setAdding] = useState(false);
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  function updatePair(index: number, field: "key" | "value", value: string) {
    setPairs((prev) =>
      prev.map((pair, i) => (i === index ? { ...pair, [field]: value } : pair))
    );
  }

  function addPairRow() {
    setPairs((prev) => [...prev, { key: "", value: "" }]);
  }

  function removePairRow(index: number) {
    setPairs((prev) => prev.filter((_, i) => i !== index));
  }

  async function handleAddTestCase() {
    setError(null);
    const input_vars: Record<string, string> = {};
    for (const pair of pairs) {
      if (pair.key.trim()) {
        input_vars[pair.key.trim()] = pair.value;
      }
    }
    if (Object.keys(input_vars).length === 0) {
      setError("Add at least one input variable");
      return;
    }

    setAdding(true);
    try {
      const testCase = await createTestCase(dataset.id, {
        input_vars,
        expected_output: expectedOutput.trim() ? expectedOutput.trim() : null,
      });
      onTestCaseAdded(testCase);
      setPairs([{ key: "", value: "" }]);
      setExpectedOutput("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add test case");
    } finally {
      setAdding(false);
    }
  }

  async function handleDelete(caseId: number) {
    setDeletingId(caseId);
    setError(null);
    try {
      await deleteTestCase(dataset.id, caseId);
      onTestCaseDeleted(caseId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete test case");
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-col gap-2 rounded-lg border border-border p-3">
        <span className="text-sm font-medium">New test case</span>
        {pairs.map((pair, index) => (
          <div key={index} className="flex items-center gap-2">
            <Input
              value={pair.key}
              onChange={(e) => updatePair(index, "key", e.target.value)}
              placeholder="variable name"
              className="max-w-[200px]"
            />
            <Input
              value={pair.value}
              onChange={(e) => updatePair(index, "value", e.target.value)}
              placeholder="value"
            />
            <Button
              variant="ghost"
              size="sm"
              onClick={() => removePairRow(index)}
              disabled={pairs.length === 1}
            >
              Remove
            </Button>
          </div>
        ))}
        <div>
          <Button variant="outline" size="sm" onClick={addPairRow}>
            Add variable
          </Button>
        </div>
        <Input
          value={expectedOutput}
          onChange={(e) => setExpectedOutput(e.target.value)}
          placeholder="Expected output (optional)"
        />
        {error && <p className="text-sm text-destructive">{error}</p>}
        <div>
          <Button onClick={handleAddTestCase} disabled={adding}>
            {adding ? "Adding..." : "Add test case"}
          </Button>
        </div>
      </div>

      <div className="flex flex-col gap-2">
        <span className="text-sm font-medium">
          Test cases ({testCases.length})
        </span>
        {testCases.length === 0 ? (
          <p className="text-sm text-muted-foreground">No test cases yet.</p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Input vars</TableHead>
                <TableHead>Expected output</TableHead>
                <TableHead />
              </TableRow>
            </TableHeader>
            <TableBody>
              {testCases.map((tc) => (
                <TableRow key={tc.id}>
                  <TableCell>
                    <div className="flex flex-col gap-0.5">
                      {inputVarsToPairs(tc.input_vars).map(({ key, value }) => (
                        <span key={key} className="text-xs">
                          <span className="text-muted-foreground">{key}:</span> {value}
                        </span>
                      ))}
                    </div>
                  </TableCell>
                  <TableCell>{tc.expected_output ?? "—"}</TableCell>
                  <TableCell>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleDelete(tc.id)}
                      disabled={deletingId === tc.id}
                    >
                      {deletingId === tc.id ? "Deleting..." : "Delete"}
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </div>
    </div>
  );
}
