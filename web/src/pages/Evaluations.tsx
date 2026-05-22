import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { toast } from 'sonner';
import { apiRequest } from '@/lib/api/client';
import type { ConversationListResponse, RunEvaluationResponse } from '@/lib/api/types';
import { Button } from '@/components/ui/button';
import { Checkbox } from '@/components/ui/checkbox';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Play } from 'lucide-react';

const CRITERIA = [
  { value: 'helpfulness', label: 'Helpfulness', description: 'Did the assistant resolve the request?' },
  { value: 'tone', label: 'Tone', description: 'Was the assistant professional and empathetic?' },
  { value: 'resolution', label: 'Resolution', description: 'Was the conversation resolved satisfactorily?' },
  { value: 'clarity', label: 'Clarity', description: 'Were responses clear and easy to understand?' },
];

const MODELS = [
  { value: 'gpt-4o-mini', label: 'GPT-4o mini (OpenAI)' },
  { value: 'gpt-4o', label: 'GPT-4o (OpenAI)' },
  { value: 'claude-3-5-haiku-20241022', label: 'Claude 3.5 Haiku (Anthropic)' },
  { value: 'claude-3-5-sonnet-20241022', label: 'Claude 3.5 Sonnet (Anthropic)' },
  { value: 'gemini/gemini-2.0-flash', label: 'Gemini 2.0 Flash (Google)' },
];

export default function Evaluations() {
  const [selectedConvIds, setSelectedConvIds] = useState<Set<string>>(new Set());
  const [selectedCriteria, setSelectedCriteria] = useState<Set<string>>(new Set(['helpfulness']));
  const [model, setModel] = useState('gpt-4o-mini');
  const [page] = useState(0);

  const { data: conversations, isLoading } = useQuery<ConversationListResponse>({
    queryKey: ['conversations-eval', page],
    queryFn: () => apiRequest(`/conversations?skip=0&limit=100&time_range=all`),
  });

  const runMutation = useMutation({
    mutationFn: () =>
      apiRequest<RunEvaluationResponse>('/evaluations/run', {
        method: 'POST',
        body: JSON.stringify({
          conversation_ids: Array.from(selectedConvIds),
          criteria: Array.from(selectedCriteria),
          model,
        }),
      }),
    onSuccess: (data) => toast.success(data.message),
    onError: (e: any) => toast.error(e.message),
  });

  const toggleConv = (id: string) => {
    setSelectedConvIds((prev) => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });
  };

  const toggleCriteria = (c: string) => {
    setSelectedCriteria((prev) => {
      const next = new Set(prev);
      next.has(c) ? next.delete(c) : next.add(c);
      return next;
    });
  };

  const selectAll = () => {
    if (conversations) setSelectedConvIds(new Set(conversations.conversations.map((c) => c.id)));
  };

  const canRun = selectedConvIds.size > 0 && selectedCriteria.size > 0;

  return (
    <div className="p-6 space-y-6">
      <h1 className="text-2xl font-semibold">Evaluations</h1>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-4">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>Select conversations</CardTitle>
                  <CardDescription>{selectedConvIds.size} selected</CardDescription>
                </div>
                <Button variant="outline" size="sm" onClick={selectAll}>Select all</Button>
              </div>
            </CardHeader>
            <CardContent>
              <div className="max-h-80 overflow-y-auto space-y-2">
                {isLoading ? (
                  <p className="text-sm text-muted-foreground">Loading…</p>
                ) : !conversations?.conversations.length ? (
                  <p className="text-sm text-muted-foreground">No conversations found.</p>
                ) : (
                  conversations.conversations.map((conv) => (
                    <div
                      key={conv.id}
                      className="flex items-center gap-3 rounded-md border p-3 cursor-pointer hover:bg-muted/50"
                      onClick={() => toggleConv(conv.id)}
                    >
                      <Checkbox checked={selectedConvIds.has(conv.id)} onCheckedChange={() => toggleConv(conv.id)} />
                      <div className="min-w-0 flex-1">
                        <p className="font-mono text-sm truncate">{conv.conversation_id}</p>
                        <p className="text-xs text-muted-foreground">
                          {conv.message_count ?? 0} msgs · {conv.sentiment || 'unknown sentiment'}
                        </p>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="space-y-4">
          <Card>
            <CardHeader><CardTitle>Criteria</CardTitle></CardHeader>
            <CardContent className="space-y-3">
              {CRITERIA.map((c) => (
                <div
                  key={c.value}
                  className="flex items-start gap-3 cursor-pointer"
                  onClick={() => toggleCriteria(c.value)}
                >
                  <Checkbox checked={selectedCriteria.has(c.value)} onCheckedChange={() => toggleCriteria(c.value)} />
                  <div>
                    <Label className="cursor-pointer">{c.label}</Label>
                    <p className="text-xs text-muted-foreground">{c.description}</p>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader><CardTitle>Model</CardTitle></CardHeader>
            <CardContent>
              <Select value={model} onValueChange={setModel}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {MODELS.map((m) => (
                    <SelectItem key={m.value} value={m.value}>{m.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="mt-2 text-xs text-muted-foreground">
                Requires the corresponding API key set in your .env file.
              </p>
            </CardContent>
          </Card>

          <Button
            className="w-full"
            disabled={!canRun || runMutation.isPending}
            onClick={() => runMutation.mutate()}
          >
            <Play className="mr-2 h-4 w-4" />
            {runMutation.isPending
              ? 'Running…'
              : `Run ${selectedConvIds.size * selectedCriteria.size} evaluation(s)`}
          </Button>

          <p className="text-xs text-center text-muted-foreground">
            Results appear in each conversation's detail view.
          </p>
        </div>
      </div>
    </div>
  );
}
