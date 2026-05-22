import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { apiRequest } from '@/lib/api/client';
import type { ConversationListResponse, TimeRange } from '@/lib/api/types';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { ChevronLeft, ChevronRight } from 'lucide-react';

const TIME_RANGES: { value: TimeRange; label: string }[] = [
  { value: 'all', label: 'All time' },
  { value: '24h', label: 'Last 24h' },
  { value: '7d', label: 'Last 7 days' },
  { value: '30d', label: 'Last 30 days' },
  { value: '90d', label: 'Last 90 days' },
];

const SENTIMENT_COLORS: Record<string, string> = {
  positive: 'bg-green-100 text-green-800',
  negative: 'bg-red-100 text-red-800',
  neutral: 'bg-gray-100 text-gray-800',
};

export default function Conversations() {
  const [page, setPage] = useState(0);
  const [range, setRange] = useState<TimeRange>('all');
  const limit = 50;

  const { data, isLoading } = useQuery<ConversationListResponse>({
    queryKey: ['conversations', page, range],
    queryFn: () =>
      apiRequest(`/conversations?skip=${page * limit}&limit=${limit}&time_range=${range}`),
  });

  return (
    <div className="p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Conversations</h1>
        <Select value={range} onValueChange={(v) => { setRange(v as TimeRange); setPage(0); }}>
          <SelectTrigger className="w-40">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {TIME_RANGES.map((r) => (
              <SelectItem key={r.value} value={r.value}>{r.label}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>ID</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Sentiment</TableHead>
              <TableHead>Messages</TableHead>
              <TableHead>Labels</TableHead>
              <TableHead>End time</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center text-muted-foreground py-8">Loading…</TableCell>
              </TableRow>
            ) : !data?.conversations.length ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center text-muted-foreground py-8">
                  No conversations. <Link to="/upload" className="underline">Upload data</Link> to get started.
                </TableCell>
              </TableRow>
            ) : (
              data.conversations.map((conv) => (
                <TableRow key={conv.id} className="cursor-pointer hover:bg-muted/50">
                  <TableCell>
                    <Link to={`/conversations/${conv.id}`} className="font-mono text-sm hover:underline">
                      {conv.conversation_id.slice(0, 16)}…
                    </Link>
                  </TableCell>
                  <TableCell>
                    <span className="text-sm">{conv.status || '—'}</span>
                  </TableCell>
                  <TableCell>
                    {conv.sentiment ? (
                      <Badge className={SENTIMENT_COLORS[conv.sentiment.toLowerCase()] || ''} variant="outline">
                        {conv.sentiment}
                      </Badge>
                    ) : '—'}
                  </TableCell>
                  <TableCell>{conv.message_count ?? '—'}</TableCell>
                  <TableCell>
                    <div className="flex flex-wrap gap-1">
                      {conv.labels.map((l) => (
                        <Badge key={l.id} variant="secondary" className="text-xs">{l.name}</Badge>
                      ))}
                    </div>
                  </TableCell>
                  <TableCell className="text-sm text-muted-foreground">
                    {conv.end_time ? new Date(conv.end_time).toLocaleDateString() : '—'}
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {data && data.total_pages > 1 && (
        <div className="flex items-center justify-between text-sm text-muted-foreground">
          <span>Page {page + 1} of {data.total_pages} ({data.total} total)</span>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={() => setPage(p => p - 1)} disabled={page === 0}>
              <ChevronLeft className="h-4 w-4" />
            </Button>
            <Button variant="outline" size="sm" onClick={() => setPage(p => p + 1)} disabled={page + 1 >= data.total_pages}>
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
