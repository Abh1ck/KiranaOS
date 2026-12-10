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
import { api, type DashboardPayload } from "@/lib/api";
import { formatDateTime, formatINR } from "@/lib/format";
import {
  ChartContainer,
  DropdownSelect,
  EmptyState,
  KpiCard,
  LoadingSkeleton,
  PageHeader,
  StatusBadge,
} from "@/components/shared";
import { Button } from "@/components/ui/button";

type Period = "daily" | "weekly" | "monthly";

export function DashboardPage() {
  const [period, setPeriod] = React.useState<Period>("weekly");
  const [data, setData] = React.useState<DashboardPayload | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const { customers, settings } = useStore();
  const navigate = useNavigate();

  const loadDashboard = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getDashboard(period);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  }, [period]);

  React.useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  if (loading && !data) {
    return (
      <div className="space-y-6">
        <PageHeader title="Store overview" subtitle={`Loading metrics for ${settings.storeName}`} />
        <LoadingSkeleton rows={6} />
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="space-y-6">
        <PageHeader title="Store overview" subtitle={settings.storeName} />
        <EmptyState
          title="Unable to load store overview"
          description={error}
          action={<Button onClick={() => void loadDashboard()}>Retry</Button>}
        />
      </div>
    );
  }

  const kpis = data!.kpis;
  const maxUnits = Math.max(1, ...data!.top_products.map((t) => t.units));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Store overview"
        subtitle={`Live sales, stock health, and pending collections for ${settings.storeName}`}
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
          value={formatINR(kpis.revenue)}
          comparison={`${kpis.revenue_delta_pct >= 0 ? "+" : ""}${kpis.revenue_delta_pct}% vs previous period`}
          tone={kpis.revenue_delta_pct >= 0 ? "positive" : "warning"}
        />
        <KpiCard
          label={period === "daily" ? "Today's orders" : "Total orders"}
          value={String(kpis.orders_count)}
          comparison={`${kpis.orders_delta >= 0 ? "+" : ""}${kpis.orders_delta} vs previous period`}
          tone={kpis.orders_delta >= 0 ? "positive" : "neutral"}
        />
        <KpiCard
          label="Gross profit estimate"
          value={formatINR(kpis.gross_profit_estimate)}
          comparison={`~${kpis.margin_pct}% estimated margin`}
        />
        <KpiCard
          label="Outstanding payments"
          value={formatINR(kpis.outstanding_payments)}
          comparison={`${kpis.pending_customers_count} customers pending`}
          tone={kpis.outstanding_payments > 0 ? "warning" : "neutral"}
        />
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <ChartContainer
          title="Revenue trend"
          subtitle="Confirmed store sales from SQLite order records"
          className="xl:col-span-2"
        >
          <div className="h-[280px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data!.sales_series} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="revenueFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#327A68" stopOpacity={0.18} />
                    <stop offset="95%" stopColor="#327A68" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="#E7EBE8" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="label" tick={{ fill: "#78827D", fontSize: 12 }} axisLine={false} tickLine={false} />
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
                <Area type="monotone" dataKey="revenue" stroke="#327A68" strokeWidth={2} fill="url(#revenueFill)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </ChartContainer>

        <section className="rounded-xl border border-[#E7EBE8] bg-white p-5">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-[15px] font-medium text-[#202824]">Low-stock alerts</h2>
              <p className="mt-0.5 text-xs text-[#78827D]">
                {data!.low_stock_products.length} items at or below minimum threshold
              </p>
            </div>
            <Button variant="ghost" size="sm" onClick={() => navigate("/inventory")}>
              View all
            </Button>
          </div>
          {data!.low_stock_products.length === 0 ? (
            <p className="text-xs text-[#78827D]">All products are currently above minimum stock.</p>
          ) : (
            <ul className="divide-y divide-[#E7EBE8]">
              {data!.low_stock_products.map((item) => (
                <li key={item.id} className="flex items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-[#202824]">{item.name}</p>
                    <p className="text-xs text-[#78827D]">
                      Min {item.min_stock_level} {item.unit}
                    </p>
                  </div>
                  <StatusBadge
                    label={`${item.stock_quantity} ${item.unit}`}
                    tone={item.stock_quantity <= 5 ? "danger" : "warning"}
                  />
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <section className="rounded-xl border border-[#E7EBE8] bg-white p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-[15px] font-medium text-[#202824]">Recent orders</h2>
            <Button variant="ghost" size="sm" onClick={() => navigate("/orders")}>
              All orders
            </Button>
          </div>
          <ul className="divide-y divide-[#E7EBE8]">
            {data!.recent_orders.map((ord) => (
              <li key={ord.id} className="flex items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-[#202824]">{ord.customer_name}</p>
                  <p className="text-xs text-[#78827D]">
                    {ord.order_number} · {formatDateTime(ord.created_at)}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-sm font-medium text-[#202824] tabular-nums">
                    {formatINR(ord.total_amount)}
                  </p>
                  <StatusBadge
                    label={ord.payment_status}
                    tone={ord.payment_status === "paid" ? "success" : ord.payment_status === "pending" ? "warning" : "danger"}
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
            {data!.top_products.map((item) => (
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
                    style={{ width: `${Math.min(100, Math.round((item.units / maxUnits) * 100))}%` }}
                  />
                </div>
              </li>
            ))}
          </ul>
        </section>

        <section className="rounded-xl border border-[#E7EBE8] bg-white p-5">
          <div className="mb-4">
            <h2 className="text-[15px] font-medium text-[#202824]">Recommended actions</h2>
            <p className="mt-0.5 text-xs text-[#78827D]">Computed from store inventory & orders</p>
          </div>
          <ul className="space-y-3">
            {data!.recommendations.map((rec) => (
              <li key={rec.title} className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3">
                <p className="text-sm font-medium text-[#202824]">{rec.title}</p>
                <p className="mt-1 text-xs text-[#78827D]">{rec.detail}</p>
                <button
                  type="button"
                  onClick={() => navigate(rec.to)}
                  className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-[#327A68] hover:underline"
                >
                  {rec.action_label}
                  <ArrowRight className="h-3.5 w-3.5" strokeWidth={1.5} />
                </button>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <section className="rounded-xl border border-[#E7EBE8] bg-white p-5">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-[15px] font-medium text-[#202824]">Recent customer activity</h2>
          <Button variant="ghost" size="sm" onClick={() => navigate("/customers")}>
            Customer directory
          </Button>
        </div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {customers.slice(0, 4).map((c) => (
            <div key={c.id} className="rounded-lg border border-[#E7EBE8] p-3">
              <div className="flex items-center justify-between gap-2">
                <p className="truncate text-sm font-medium text-[#202824]">{c.name}</p>
                <StatusBadge label={c.preferredLanguage.toUpperCase()} tone="info" />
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
