import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { RunLauncher } from "@/components/RunLauncher";

export default function NewRunPage() {
  return (
    <div className="flex flex-1 flex-col gap-6 p-6">
      <h1 className="text-2xl font-semibold">New run</h1>
      <Card className="max-w-xl">
        <CardHeader>
          <CardTitle>Launch evaluation</CardTitle>
        </CardHeader>
        <CardContent>
          <RunLauncher />
        </CardContent>
      </Card>
    </div>
  );
}
