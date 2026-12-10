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
import { formatINR } from "@/lib/format";
import { ChartContainer, KpiCard, PageHeader, StatusBadge } from "@/components/shared";

const WEEKLY_COMPARISON = [
  { day: "Mon", previous: 7600, current: 8420 },
  { day: "Tue", previous: 8100, current: 9150 },
  { day: "Wed", previous: 7400, current: 7890 },
  { day: "Thu", previous: 8500, current: 9640 },
  { day: "Fri", previous: 9400, current: 10820 },
  { day: "Sat", previous: 11800, current: 13450 },
  { day: "Sun", previous: 12300, current: 14920 },
];

const FORECAST_ROWS = [
  {
    product: "Amul Taaza Toned Milk 1L",
    next7d: "128 litres",
    next30d: "540 litres",
    currentStock: "6 litres",
    note: "Weekend demand +28% above weekday average",
  },
  {
    product: "Maggi 2-Minute Noodles 70g",
    next7d: "155 pcs",
    next30d: "640 pcs",
    currentStock: "48 pcs",
    note: "Sunday spike observed across last 4 weeks",
  },
  {
    product: "Aashirvaad Shudh Chakki Atta 5kg",
    next7d: "18 packs",
    next30d: "72 packs",
    currentStock: "8 packs",
    note: "Consistent weekly staples demand",
  },
  {
    product: "Britannia 100% Whole Wheat Bread",
    next7d: "22 packs",
    next30d: "88 packs",
    currentStock: "19 packs",
    note: "Slow-moving relative to shelf expiry (2 days)",
  },
];

export function GrowthInsightsPage() {
  const [horizon, setHorizon] = React.useState<"7d" | "30d">("7d");

  return (
    <div className="space-y-6">
      <PageHeader
        title="Growth Insights"
        subtitle="Historical sales comparisons, product velocity, and clearly labelled demand estimates"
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
        <KpiCard label="Weekly revenue" value={formatINR(74290)} comparison="+14.1% vs previous week" tone="positive" />
        <KpiCard label="Monthly revenue" value={formatINR(278790)} comparison="+11.4% vs previous month" tone="positive" />
        <KpiCard label="Monthly profit estimate" value={formatINR(47390)} comparison="~17.0% gross margin" />
        <KpiCard label="Repeat customer rate" value="68%" comparison="42 returning buyers this month" />
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <ChartContainer
          title="Current week vs previous week"
          subtitle="Actual recorded daily revenue (INR)"
          className="xl:col-span-2"
        >
          <div className="h-[290px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={WEEKLY_COMPARISON}>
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
            <h2 className="text-[15px] font-medium text-[#202824]">AI recommendations</h2>
            <StatusBadge label="Grounded" tone="info" />
          </div>
          <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3 text-xs">
            <p className="font-medium text-[#202824]">Weekend Maggi & Milk surge</p>
            <p className="mt-1 text-[#78827D]">
              Maggi sales increase on Sundays (+24%). Keep at least 60 packs before Saturday evening.
            </p>
          </div>
          <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3 text-xs">
            <p className="font-medium text-[#202824]">Milk stock insufficient for weekend</p>
            <p className="mt-1 text-[#78827D]">
              Amul Taaza 1L dropped to 6 litres vs 18L/day weekend demand.
            </p>
          </div>
          <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3 text-xs">
            <p className="font-medium text-[#202824]">Slow-moving bakery alert</p>
            <p className="mt-1 text-[#78827D]">
              Britannia Whole Wheat Bread is moving slower than reorder pace; reduce next PO by 20%.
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
              Weighted moving-average estimates based on historical orders and weekday patterns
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
                <th scope="col" className="px-4 py-2.5 text-xs font-medium text-[#78827D]">
                  Estimated demand ({horizon})
                </th>
                <th scope="col" className="px-4 py-2.5 text-xs font-medium text-[#78827D]">Pattern explanation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E7EBE8]">
              {FORECAST_ROWS.map((row) => (
                <tr key={row.product}>
                  <td className="px-4 py-3 font-medium text-[#202824]">{row.product}</td>
                  <td className="px-4 py-3 text-xs text-[#78827D] tabular-nums">{row.currentStock}</td>
                  <td className="px-4 py-3 text-xs font-medium text-[#327A68] tabular-nums">
                    {horizon === "7d" ? row.next7d : row.next30d}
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
