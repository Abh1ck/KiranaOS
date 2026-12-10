import * as React from "react";
import { Download } from "lucide-react";
import { api } from "@/lib/api";
import { useStore } from "@/context/StoreContext";
import { useToast } from "@/components/ui/toast";
import { formatINR } from "@/lib/format";
import { EmptyState, LoadingSkeleton, PageHeader, StatusBadge } from "@/components/shared";
import { Button } from "@/components/ui/button";

type ReportType = "daily" | "weekly" | "monthly" | "products" | "inventory" | "payments";

const REPORT_TABS: { id: ReportType; label: string }[] = [
  { id: "daily", label: "Daily" },
  { id: "weekly", label: "Weekly" },
  { id: "monthly", label: "Monthly" },
  { id: "products", label: "Product performance" },
  { id: "inventory", label: "Inventory" },
  { id: "payments", label: "Payments" },
];

export function ReportsPage() {
  const { settings } = useStore();
  const { pushToast } = useToast();
  const [activeTab, setActiveTab] = React.useState<ReportType>("weekly");
  const [report, setReport] = React.useState<any>(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  const loadReport = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setReport(await api.getReportSummary(activeTab));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load report");
    } finally {
      setLoading(false);
    }
  }, [activeTab]);

  React.useEffect(() => {
    void loadReport();
  }, [loadReport]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reports"
        subtitle="Operational, inventory, and financial summaries backed by store records"
        actions={
          <Button
            onClick={() =>
              pushToast({
                title: "Report PDF export",
                description: `Full report PDF exporter activates in Phase 7 (${activeTab}).`,
                tone: "info",
              })
            }
          >
            <Download className="h-4 w-4" strokeWidth={1.5} />
            Export PDF
          </Button>
        }
      />

      <div className="flex flex-wrap gap-1.5 border-b border-[#E7EBE8] pb-3">
        {REPORT_TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
              activeTab === tab.id
                ? "bg-[#EDF3F0] text-[#202824]"
                : "text-[#78827D] hover:bg-white hover:text-[#202824]"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {loading && !report ? (
        <LoadingSkeleton rows={6} />
      ) : error && !report ? (
        <EmptyState
          title="Unable to load report"
          description={error}
          action={<Button onClick={() => void loadReport()}>Retry</Button>}
        />
      ) : (
        <section className="rounded-xl border border-[#E7EBE8] bg-white p-6 space-y-5">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-medium text-[#202824]">
                {REPORT_TABS.find((t) => t.id === activeTab)?.label} report
              </h2>
              <p className="text-xs text-[#78827D]">{settings.storeName} · Currency: INR</p>
            </div>
            <StatusBadge label="Live SQLite metrics" tone="success" />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-4">
              <p className="text-xs text-[#78827D]">Inventory cost valuation</p>
              <p className="mt-1 text-xl font-medium text-[#202824] tabular-nums">
                {formatINR(report.inventory_cost_valuation)}
              </p>
            </div>
            <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-4">
              <p className="text-xs text-[#78827D]">Inventory retail valuation</p>
              <p className="mt-1 text-xl font-medium text-[#202824] tabular-nums">
                {formatINR(report.inventory_retail_valuation)}
              </p>
            </div>
            <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-4">
              <p className="text-xs text-[#78827D]">Period revenue / Pending khata</p>
              <p className="mt-1 text-xl font-medium text-[#202824] tabular-nums">
                {formatINR(report.period_revenue)} / {formatINR(report.outstanding_payments)}
              </p>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead className="border-b border-[#E7EBE8] bg-[#F7F8F7]">
                <tr>
                  <th scope="col" className="px-4 py-2.5 text-xs font-medium text-[#78827D]">Item / Order</th>
                  <th scope="col" className="px-4 py-2.5 text-xs font-medium text-[#78827D]">Category / Method</th>
                  <th scope="col" className="px-4 py-2.5 text-right text-xs font-medium text-[#78827D]">Stock / Amount</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E7EBE8]">
                {activeTab === "inventory" || activeTab === "products"
                  ? report.products.map((p: any) => (
                      <tr key={p.id}>
                        <td className="px-4 py-2.5 font-medium text-[#202824]">{p.name}</td>
                        <td className="px-4 py-2.5 text-xs text-[#78827D]">{p.category}</td>
                        <td className="px-4 py-2.5 text-right text-xs tabular-nums">
                          {p.stock_quantity} {p.unit} ({formatINR(p.selling_price)})
                        </td>
                      </tr>
                    ))
                  : report.orders.map((o: any) => (
                      <tr key={o.id}>
                        <td className="px-4 py-2.5 font-medium text-[#202824]">
                          {o.order_number} · {o.customer_name}
                        </td>
                        <td className="px-4 py-2.5 text-xs text-[#78827D]">
                          {(o.payment_method ?? "upi").toUpperCase()} · {o.payment_status}
                        </td>
                        <td className="px-4 py-2.5 text-right text-xs font-medium tabular-nums">
                          {formatINR(o.total_amount, true)}
                        </td>
                      </tr>
                    ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
