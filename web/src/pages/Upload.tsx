import { useState, useCallback } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { uploadFiles, apiRequest } from '@/lib/api/client';
import type { DataSource, IngestResult } from '@/lib/api/types';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Upload as UploadIcon } from 'lucide-react';

const STATUS_COLORS: Record<string, string> = {
  pending: 'bg-yellow-100 text-yellow-800',
  processing: 'bg-blue-100 text-blue-800',
  completed: 'bg-green-100 text-green-800',
  failed: 'bg-red-100 text-red-800',
};

export default function Upload() {
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const qc = useQueryClient();

  const { data: sources } = useQuery<DataSource[]>({
    queryKey: ['data-sources'],
    queryFn: () => apiRequest('/data-sources'),
    refetchInterval: 5000,
  });

  const detectType = (file: File): string | null => {
    const name = file.name.toLowerCase();
    if (name.endsWith('.csv')) return 'csv';
    if (name.endsWith('.jsonl') || name.endsWith('.ndjson')) return 'jsonl';
    if (name.endsWith('.json')) return 'json';
    return null;
  };

  const handleFiles = useCallback(async (files: File[]) => {
    const groups: Record<string, File[]> = {};
    for (const file of files) {
      const type = detectType(file);
      if (!type) {
        toast.error(`${file.name}: unsupported file type`);
        continue;
      }
      groups[type] = [...(groups[type] || []), file];
    }

    if (!Object.keys(groups).length) return;
    setUploading(true);

    try {
      for (const [type, typeFiles] of Object.entries(groups)) {
        const res = await uploadFiles(`/ingest/${type}`, typeFiles);
        const results: IngestResult[] = await res.json();
        results.forEach((r) => toast.success(`${r.filename} queued for processing`));
      }
      qc.invalidateQueries({ queryKey: ['data-sources'] });
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setUploading(false);
    }
  }, [qc]);

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    handleFiles(Array.from(e.dataTransfer.files));
  };

  const onInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) handleFiles(Array.from(e.target.files));
  };

  return (
    <div className="p-6 space-y-6">
      <h1 className="text-2xl font-semibold">Upload</h1>

      <Card
        className={`border-2 border-dashed transition-colors cursor-pointer ${dragging ? 'border-primary bg-primary/5' : 'border-muted-foreground/25'}`}
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
      >
        <CardContent className="flex flex-col items-center justify-center py-12 gap-4">
          <UploadIcon className="h-10 w-10 text-muted-foreground" />
          <div className="text-center">
            <p className="font-medium">Drop files here or click to browse</p>
            <p className="text-sm text-muted-foreground">Supports CSV, JSON, JSONL — max 32MB per file</p>
          </div>
          <label>
            <input
              type="file"
              multiple
              accept=".csv,.json,.jsonl"
              className="hidden"
              onChange={onInputChange}
            />
            <Button variant="outline" disabled={uploading} asChild>
              <span>{uploading ? 'Uploading…' : 'Browse files'}</span>
            </Button>
          </label>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Upload history</CardTitle>
          <CardDescription>Files refresh every 5 seconds while processing</CardDescription>
        </CardHeader>
        <CardContent>
          {!sources?.length ? (
            <p className="text-sm text-muted-foreground">No uploads yet.</p>
          ) : (
            <div className="space-y-2">
              {sources.map((s) => (
                <div key={s.id} className="flex items-center justify-between rounded-md border p-3">
                  <div>
                    <p className="text-sm font-medium">{s.filename}</p>
                    <p className="text-xs text-muted-foreground">
                      {s.file_type.toUpperCase()} · {new Date(s.created_at).toLocaleString()}
                      {s.row_count != null && ` · ${s.row_count} conversations`}
                    </p>
                    {s.error_message && (
                      <p className="text-xs text-destructive mt-1">{s.error_message}</p>
                    )}
                  </div>
                  <Badge className={STATUS_COLORS[s.status] || ''} variant="outline">
                    {s.status}
                  </Badge>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
