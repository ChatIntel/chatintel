import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { apiRequest } from '@/lib/api/client';
import type { ConversationDetail as ConvDetail, EvaluationResponse } from '@/lib/api/types';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Separator } from '@/components/ui/separator';
import { ChevronLeft } from 'lucide-react';
import { cn } from '@/lib/utils';

export default function ConversationDetail() {
  const { id } = useParams<{ id: string }>();

  const { data: conv, isLoading } = useQuery<ConvDetail>({
    queryKey: ['conversation', id],
    queryFn: () => apiRequest(`/conversations/${id}`),
    enabled: !!id,
  });

  const { data: evals } = useQuery<EvaluationResponse[]>({
    queryKey: ['evaluations', id],
    queryFn: () => apiRequest(`/evaluations/conversations/${id}`),
    enabled: !!id,
  });

  if (isLoading) return <div className="p-6 text-muted-foreground">Loading…</div>;
  if (!conv) return <div className="p-6 text-muted-foreground">Conversation not found.</div>;

  return (
    <div className="p-6 space-y-6 max-w-4xl">
      <div className="flex items-center gap-2">
        <Link to="/conversations" className="flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground">
          <ChevronLeft className="h-4 w-4" />
          Back
        </Link>
      </div>

      <div className="flex items-start justify-between">
        <div>
          <h1 className="font-mono text-lg font-semibold">{conv.conversation_id}</h1>
          <div className="mt-1 flex flex-wrap gap-2 text-sm text-muted-foreground">
            {conv.platform && <span>Platform: {conv.platform}</span>}
            {conv.status && <span>· Status: {conv.status}</span>}
            {conv.message_count && <span>· {conv.message_count} messages</span>}
          </div>
        </div>
        <div className="flex flex-wrap gap-1">
          {conv.labels.map((l) => (
            <Badge key={l.id} variant="secondary">{l.name}</Badge>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4">
        <Card>
          <CardHeader className="pb-1"><CardTitle className="text-xs text-muted-foreground">Sentiment</CardTitle></CardHeader>
          <CardContent><p className="font-medium">{conv.sentiment || '—'}</p></CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-1"><CardTitle className="text-xs text-muted-foreground">Satisfaction</CardTitle></CardHeader>
          <CardContent><p className="font-medium">{conv.satisfaction_score ?? '—'}</p></CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-1"><CardTitle className="text-xs text-muted-foreground">Duration</CardTitle></CardHeader>
          <CardContent>
            <p className="font-medium">
              {conv.duration_seconds ? `${Math.round(conv.duration_seconds)}s` : '—'}
            </p>
          </CardContent>
        </Card>
      </div>

      {evals && evals.length > 0 && (
        <Card>
          <CardHeader><CardTitle>Evaluations</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            {evals.map((e) => (
              <div key={e.id} className="flex items-start justify-between gap-4">
                <div>
                  <span className="text-sm font-medium capitalize">{e.criteria}</span>
                  <p className="text-sm text-muted-foreground mt-0.5">{e.reasoning}</p>
                </div>
                <div className="text-right shrink-0">
                  <span className="text-lg font-semibold">{e.score?.toFixed(1) ?? '—'}</span>
                  <span className="text-xs text-muted-foreground">/10</span>
                  <p className="text-xs text-muted-foreground">{e.evaluator_model}</p>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader><CardTitle>Transcript</CardTitle></CardHeader>
        <CardContent className="space-y-3">
          {!conv.messages?.length ? (
            <p className="text-muted-foreground">No messages.</p>
          ) : (
            conv.messages.map((msg, i) => (
              <div
                key={i}
                className={cn(
                  'flex flex-col rounded-lg p-3 text-sm',
                  msg.role === 'user' ? 'bg-muted ml-8' : 'bg-primary/5 mr-8'
                )}
              >
                <span className="text-xs font-semibold uppercase text-muted-foreground mb-1">{msg.role}</span>
                <p className="whitespace-pre-wrap">{msg.content}</p>
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </div>
  );
}
