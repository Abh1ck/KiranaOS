import * as React from "react";
import { useNavigate } from "react-router-dom";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowRight } from "lucide-react";
import { useStore } from "@/context/StoreContext";
import { SALES_SERIES } from "@/data/mockData";
import { formatDateTime, formatINR } from "@/lib/format";
import {
  ChartContainer,
  DropdownSelect,
  KpiCard,
  PageHeader,
  StatusBadge,
} from "@/components/shared";
import { Button } from "@/components/ui/button";

type Period = "daily" | "weekly" | "monthly";

const PERIOD_KPIS: Record<
  Period,
  { revenue: number; orders: number; profit: number; compRevenue: string; compOrders: string }
> = {
  daily: {
    revenue: 11420,
    orders: 56,
    profit: 1940,
    compRevenue: "+9% vs yesterday",
    compOrders: "4 more vs yesterday",
  },
  weekly: {
    revenue: 74290,
    orders: 307,
    profit: 12630,
    compRevenue: "+14% vs last week",
    compOrders: "28 more vs last week",
  },
  monthly: {
    revenue: 278790,
    orders: 1155,
    profit: 47390,
    compRevenue: "+11% vs last month",
    compOrders: "94 more vs last month",
  },
};

export function DashboardPage() {
  const [period, setPeriod] = React.useState<Period>("weekly");
  const { products, orders, customers } = useStore();
  const navigate = useNavigate();

  const lowStock = products.filter((p) => p.stockQuantity <= p.minStockLevel);
  const totalOutstanding = customers.reduce((sum, c) => sum + c.outstandingBalance, 0);
  const kpi = PERIOD_KPIS[period];
  const chartData = SALES_SERIES[period];

  const topProducts = [
    { name: "Maggi 2-Minute Noodles 70g", units: 142, revenue: 1988 },
    { name: "Amul Taaza Toned Milk 1L", units: 118, revenue: 6372 },
    { name: "Aashirvaad Shudh Chakki Atta 5kg", units: 36, revenue: 8820 },
    { name: "Parle-G Gold Biscuits 80g", units: 164, revenue: 1640 },
  ];

  const recommendations = [
    {
      title: "Restock Amul Taaza Milk before weekend",
      detail: "6 litres left against a minimum of 15. Sunday milk volume rises 28%.",
      actionLabel: "Review supplier PO",
      to: "/suppliers",
    },
    {
      title: "Follow up on pending khata balances",
      detail: `${customers.filter((c) => c.outstandingBalance > 0).length} customers owe ${formatINR(totalOutstanding)} total.`,
      actionLabel: "Open voice & calls",
      to: "/voice",
    },
    {
      title: "Brooke Bond Red Label Tea is low",
      detail: "4 packs remaining (min 10). Metro FMCG delivers in 2 days.",
      actionLabel: "View inventory",
      to: "/inventory",
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Store overview"
        subtitle="Daily sales, stock health, and pending collections for Sharma General Store"
        actions={
          <DropdownSelect<Period>
            label="Select time period"
            value={period}
            onChange={setPeriod}
            options={[
              { value: "daily", label: "Today" },
              { value: "weekly", label: "This week" },
              { value: "monthly", label: "This month" },
            ]}
          />
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label={period === "daily" ? "Today's revenue" : period === "weekly" ? "Weekly revenue" : "Monthly revenue"}
          value={formatINR(kpi.revenue)}
          comparison={kpi.compRevenue}
          tone="positive"
        />
        <KpiCard
          label={period === "daily" ? "Today's orders" : "Total orders"}
          value={String(kpi.orders)}
          comparison={kpi.compOrders}
          tone="positive"
        />
        <KpiCard
          label="Gross profit estimate"
          value={formatINR(kpi.profit)}
          comparison="~17% estimated margin"
        />
        <KpiCard
          label="Outstanding payments"
          value={formatINR(totalOutstanding)}
          comparison={`${customers.filter((c) => c.outstandingBalance > 0).length} customers pending`}
          tone={totalOutstanding > 0 ? "warning" : "neutral"}
        />
      </div>

      {/* Main chart (2/3) + Low stock list (1/3) */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <ChartContainer
          title="Revenue trend"
          subtitle="Confirmed store sales across POS and assistant orders"
          className="xl:col-span-2"
        >
          <div className="h-[280px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="revenueFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#327A68" stopOpacity={0.18} />
                    <stop offset="95%" stopColor="#327A68" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="#E7EBE8" strokeDasharray="3 3" vertical={false} />
                <XAxis
                  dataKey="label"
                  tick={{ fill: "#78827D", fontSize: 12 }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  tick={{ fill: "#78827D", fontSize: 12 }}
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(v) => `₹${v >= 1000 ? `${Math.round(v / 1000)}k` : v}`}
                />
                <Tooltip
                  formatter={(value: number) => [formatINR(value), "Revenue"]}
                  contentStyle={{
                    borderRadius: 8,
                    border: "1px solid #E7EBE8",
                    boxShadow: "0 4px 12px rgba(0,0,0,0.06)",
                    fontSize: 12,
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="revenue"
                  stroke="#327A68"
                  strokeWidth={2}
                  fill="url(#revenueFill)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </ChartContainer>

        <section className="rounded-xl border border-[#E7EBE8] bg-white p-5">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-[15px] font-medium text-[#202824]">Low-stock alerts</h2>
              <p className="mt-0.5 text-xs text-[#78827D]">
                {lowStock.length} items at or below minimum threshold
              </p>
            </div>
            <Button variant="ghost" size="sm" onClick={() => navigate("/inventory")}>
              View all
            </Button>
          </div>
          <ul className="divide-y divide-[#E7EBE8]">
            {lowStock.map((item) => (
              <li key={item.id} className="flex items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-[#202824]">{item.name}</p>
                  <p className="text-xs text-[#78827D]">
                    Min {item.minStockLevel} {item.unit}
                  </p>
                </div>
                <StatusBadge
                  label={`${item.stockQuantity} ${item.unit}`}
                  tone={item.stockQuantity <= 5 ? "danger" : "warning"}
                />
              </li>
            ))}
          </ul>
        </section>
      </div>

      {/* Recent orders + Top selling + AI recommendations */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <section className="rounded-xl border border-[#E7EBE8] bg-white p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-[15px] font-medium text-[#202824]">Recent orders</h2>
            <Button variant="ghost" size="sm" onClick={() => navigate("/orders")}>
              All orders
            </Button>
          </div>
          <ul className="divide-y divide-[#E7EBE8]">
            {orders.slice(0, 4).map((ord) => (
              <li key={ord.id} className="flex items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-[#202824]">{ord.customerName}</p>
                  <p className="text-xs text-[#78827D]">
                    {ord.orderNumber} · {formatDateTime(ord.createdAt)}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-sm font-medium text-[#202824] tabular-nums">
                    {formatINR(ord.totalAmount)}
                  </p>
                  <StatusBadge
                    label={ord.paymentStatus}
                    tone={
                      ord.paymentStatus === "paid"
                        ? "success"
                        : ord.paymentStatus === "pending"
                          ? "warning"
                          : "danger"
                    }
                  />
                </div>
              </li>
            ))}
          </ul>
        </section>

        <section className="rounded-xl border border-[#E7EBE8] bg-white p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-[15px] font-medium text-[#202824]">Top-selling products</h2>
            <Button variant="ghost" size="sm" onClick={() => navigate("/growth")}>
              Analytics
            </Button>
          </div>
          <ul className="space-y-3">
            {topProducts.map((item) => (
              <li key={item.name} className="space-y-1.5">
                <div className="flex items-center justify-between text-sm">
                  <span className="truncate font-medium text-[#202824] pr-2">{item.name}</span>
                  <span className="shrink-0 text-xs text-[#78827D] tabular-nums">
                    {item.units} sold · {formatINR(item.revenue)}
                  </span>
                </div>
                <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#EDF3F0]">
                  <div
                    className="h-full rounded-full bg-[#327A68]"
                    style={{ width: `${Math.min(100, Math.round((item.units / 170) * 100))}%` }}
                  />
                </div>
              </li>
            ))}
          </ul>
        </section>

        <section className="rounded-xl border border-[#E7EBE8] bg-white p-5">
          <div className="mb-4">
            <h2 className="text-[15px] font-medium text-[#202824]">Recommended actions</h2>
            <p className="mt-0.5 text-xs text-[#78827D]">Derived from recent stock & sales</p>
          </div>
          <ul className="space-y-3">
            {recommendations.map((rec) => (
              <li key={rec.title} className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3">
                <p className="text-sm font-medium text-[#202824]">{rec.title}</p>
                <p className="mt-1 text-xs text-[#78827D]">{rec.detail}</p>
                <button
                  type="button"
                  onClick={() => navigate(rec.to)}
                  className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-[#327A68] hover:underline"
                >
                  {rec.actionLabel}
                  <ArrowRight className="h-3.5 w-3.5" strokeWidth={1.5} />
                </button>
              </li>
            ))}
          </ul>
        </section>
      </div>

      {/* Recent customer activity */}
      <section className="rounded-xl border border-[#E7EBE8] bg-white p-5">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-[15px] font-medium text-[#202824]">Recent customer activity</h2>
          <Button variant="ghost" size="sm" onClick={() => navigate("/customers")}>
            Customer directory
          </Button>
        </div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {customers.map((c) => (
            <div key={c.id} className="rounded-lg border border-[#E7EBE8] p-3">
              <div className="flex items-center justify-between gap-2">
                <p className="truncate text-sm font-medium text-[#202824]">{c.name}</p>
                <StatusBadge
                  label={c.preferredLanguage.toUpperCase()}
                  tone="info"
                />
              </div>
              <p className="mt-1 text-xs text-[#78827D] tabular-nums">
                {c.orderCount} orders · Spent {formatINR(c.totalSpent)}
              </p>
              <p className="mt-1 text-xs text-[#78827D] tabular-nums">
                Balance: {c.outstandingBalance > 0 ? formatINR(c.outstandingBalance) : "Settled"}
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
