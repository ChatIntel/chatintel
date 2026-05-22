import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import ReactECharts from 'echarts-for-react';
import { apiRequest } from '@/lib/api/client';
import type { DashboardMetrics, TimeRange } from '@/lib/api/types';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

const TIME_RANGES: { value: TimeRange; label: string }[] = [
  { value: '24h', label: 'Last 24h' },
  { value: '7d', label: 'Last 7 days' },
  { value: '30d', label: 'Last 30 days' },
  { value: '90d', label: 'Last 90 days' },
  { value: 'all', label: 'All time' },
];

export default function Dashboard() {
  const [range, setRange] = useState<TimeRange>('30d');

  const { data, isLoading } = useQuery<DashboardMetrics>({
    queryKey: ['dashboard-metrics', range],
    queryFn: () => apiRequest(`/dashboard-metrics?time_range=${range}`),
  });

  const dailyDates = [...new Set((data?.daily_conversations || []).map((d) => d.date))].sort();
  const labels = [...new Set((data?.daily_conversations || []).map((d) => d.label_name || 'Unlabelled'))];

  const series = labels.map((labelName) => ({
    name: labelName,
    type: 'bar',
    stack: 'total',
    data: dailyDates.map((date) => {
      const row = data?.daily_conversations.find((d) => d.date === date && (d.label_name || 'Unlabelled') === labelName);
      return row?.count || 0;
    }),
  }));

  const chartOptions = {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { data: labels, bottom: 0 },
    xAxis: { type: 'category', data: dailyDates },
    yAxis: { type: 'value' },
    series,
  };

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Dashboard</h1>
        <Select value={range} onValueChange={(v) => setRange(v as TimeRange)}>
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

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Total Conversations</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">
              {isLoading ? '—' : data?.summary.total_conversations.toLocaleString()}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Unique Users</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">
              {isLoading ? '—' : data?.summary.unique_users.toLocaleString()}
            </p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Conversations over time</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="h-64 flex items-center justify-center text-muted-foreground">Loading…</div>
          ) : dailyDates.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-muted-foreground">No data</div>
          ) : (
            <ReactECharts option={chartOptions} style={{ height: 300 }} />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
