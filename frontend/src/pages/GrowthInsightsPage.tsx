import * as React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, type GrowthPayload } from "@/lib/api";
import { formatINR } from "@/lib/format";
import {
  ChartContainer,
  EmptyState,
  KpiCard,
  LoadingSkeleton,
  PageHeader,
  StatusBadge,
} from "@/components/shared";
import { Button } from "@/components/ui/button";

export function GrowthInsightsPage() {
  const [horizon, setHorizon] = React.useState<"7d" | "30d">("7d");
  const [data, setData] = React.useState<GrowthPayload | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  const loadGrowth = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await api.getGrowth());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load analytics");
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    void loadGrowth();
  }, [loadGrowth]);

  if (loading && !data) {
    return (
      <div className="space-y-6">
        <PageHeader title="Growth Insights" subtitle="Computing historical comparisons" />
        <LoadingSkeleton rows={6} />
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="space-y-6">
        <PageHeader title="Growth Insights" />
        <EmptyState
          title="Unable to load growth analytics"
          description={error}
          action={<Button onClick={() => void loadGrowth()}>Retry</Button>}
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Growth Insights"
        subtitle="Historical 60-day sales comparisons, product velocity, and clearly labelled demand estimates"
        actions={
          <div className="inline-flex rounded-lg border border-[#E7EBE8] bg-white p-0.5">
            <button
              type="button"
              onClick={() => setHorizon("7d")}
              className={`rounded-md px-3 py-1.5 text-xs font-medium ${
                horizon === "7d" ? "bg-[#EDF3F0] text-[#202824]" : "text-[#78827D]"
              }`}
            >
              7-day forecast
            </button>
            <button
              type="button"
              onClick={() => setHorizon("30d")}
              className={`rounded-md px-3 py-1.5 text-xs font-medium ${
                horizon === "30d" ? "bg-[#EDF3F0] text-[#202824]" : "text-[#78827D]"
              }`}
            >
              30-day forecast
            </button>
          </div>
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="Weekly revenue"
          value={formatINR(data!.weekly_revenue)}
          comparison={`${data!.weekly_growth_pct >= 0 ? "+" : ""}${data!.weekly_growth_pct}% vs previous week`}
          tone={data!.weekly_growth_pct >= 0 ? "positive" : "warning"}
        />
        <KpiCard
          label="Monthly revenue"
          value={formatINR(data!.monthly_revenue)}
          comparison={`${data!.monthly_growth_pct >= 0 ? "+" : ""}${data!.monthly_growth_pct}% vs previous month`}
          tone={data!.monthly_growth_pct >= 0 ? "positive" : "warning"}
        />
        <KpiCard
          label="Monthly profit estimate"
          value={formatINR(data!.monthly_profit_estimate)}
          comparison="Computed from order item costs"
        />
        <KpiCard
          label="Repeat customer rate"
          value={`${data!.repeat_customer_rate}%`}
          comparison={`${data!.active_repeat_buyers} returning buyers this month`}
        />
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <ChartContainer
          title="Current week vs previous week"
          subtitle="Actual recorded daily revenue from SQLite orders"
          className="xl:col-span-2"
        >
          <div className="h-[290px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data!.weekly_comparison}>
                <CartesianGrid stroke="#E7EBE8" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="day" tick={{ fill: "#78827D", fontSize: 12 }} axisLine={false} tickLine={false} />
                <YAxis
                  tick={{ fill: "#78827D", fontSize: 12 }}
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(v) => `₹${Math.round(v / 1000)}k`}
                />
                <Tooltip
                  formatter={(value: number, name: string) => [
                    formatINR(value),
                    name === "current" ? "This week" : "Last week",
                  ]}
                />
                <Bar dataKey="previous" fill="#D5DDD9" radius={[4, 4, 0, 0]} />
                <Bar dataKey="current" fill="#327A68" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartContainer>

        <section className="rounded-xl border border-[#E7EBE8] bg-white p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-[15px] font-medium text-[#202824]">Inventory valuation</h2>
            <StatusBadge
              label={data!.has_sufficient_history ? "60d history verified" : "Limited history"}
              tone="info"
            />
          </div>
          <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3 text-xs">
            <p className="text-[#78827D]">Cost value</p>
            <p className="mt-1 text-base font-medium text-[#202824] tabular-nums">
              {formatINR(data!.inventory_cost_valuation)}
            </p>
          </div>
          <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3 text-xs">
            <p className="text-[#78827D]">Retail value</p>
            <p className="mt-1 text-base font-medium text-[#202824] tabular-nums">
              {formatINR(data!.inventory_retail_valuation)}
            </p>
          </div>
          <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3 text-xs">
            <p className="font-medium text-[#202824]">Data-grounded observations</p>
            <p className="mt-1 text-[#78827D]">
              Forecast numbers below are estimates calculated from 30-day order items and weekday distributions.
            </p>
          </div>
        </section>
      </div>

      <section className="rounded-xl border border-[#E7EBE8] bg-white p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-[15px] font-medium text-[#202824]">
              Demand forecast ({horizon === "7d" ? "Next 7 days" : "Next 30 days"})
            </h2>
            <p className="mt-0.5 text-xs text-[#78827D]">
              Estimated demand computed from historical order velocity
            </p>
          </div>
          <StatusBadge label="Estimate (not guaranteed)" tone="warning" />
        </div>

        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead className="border-b border-[#E7EBE8] bg-[#F7F8F7]">
              <tr>
                <th scope="col" className="px-4 py-2.5 text-xs font-medium text-[#78827D]">Product</th>
                <th scope="col" className="px-4 py-2.5 text-xs font-medium text-[#78827D]">Current stock</th>
                <th scope="col" className="px-4 py-2.5 text-xs font-medium text-[#78827D]">30d actual sold</th>
                <th scope="col" className="px-4 py-2.5 text-xs font-medium text-[#78827D]">
                  Estimated demand ({horizon})
                </th>
                <th scope="col" className="px-4 py-2.5 text-xs font-medium text-[#78827D]">Pattern explanation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E7EBE8]">
              {data!.forecasts.map((row) => (
                <tr key={row.product_id}>
                  <td className="px-4 py-3 font-medium text-[#202824]">{row.product_name}</td>
                  <td className="px-4 py-3 text-xs text-[#78827D] tabular-nums">
                    {row.current_stock} {row.unit}
                  </td>
                  <td className="px-4 py-3 text-xs text-[#78827D] tabular-nums">
                    {row.sold_last_30d} {row.unit}
                  </td>
                  <td className="px-4 py-3 text-xs font-medium text-[#327A68] tabular-nums">
                    {horizon === "7d" ? row.estimated_7d_demand : row.estimated_30d_demand} {row.unit}
                  </td>
                  <td className="px-4 py-3 text-xs text-[#78827D]">{row.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
