import * as React from "react";
import { Download } from "lucide-react";
import { useStore } from "@/context/StoreContext";
import { useToast } from "@/components/ui/toast";
import { formatINR } from "@/lib/format";
import { PageHeader, StatusBadge } from "@/components/shared";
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
  const { products, orders, customers } = useStore();
  const { pushToast } = useToast();
  const [activeTab, setActiveTab] = React.useState<ReportType>("weekly");

  const inventoryCostValue = products.reduce(
    (sum, p) => sum + p.purchasePrice * p.stockQuantity,
    0
  );
  const inventoryRetailValue = products.reduce(
    (sum, p) => sum + p.sellingPrice * p.stockQuantity,
    0
  );
  const totalCollected = orders
    .filter((o) => o.paymentStatus === "paid")
    .reduce((sum, o) => sum + o.totalAmount, 0);
  const totalPending = customers.reduce((sum, c) => sum + c.outstandingBalance, 0);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reports"
        subtitle="Operational, inventory, and financial summaries with PDF export"
        actions={
          <Button
            onClick={() =>
              pushToast({
                title: "PDF export queued",
                description: `ReportLab PDF download for ${activeTab} report connects in Phase 5/7.`,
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

      <section className="rounded-xl border border-[#E7EBE8] bg-white p-6 space-y-5">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-medium text-[#202824]">
              {REPORT_TABS.find((t) => t.id === activeTab)?.label} report
            </h2>
            <p className="text-xs text-[#78827D]">Sharma General Store · Currency: INR</p>
          </div>
          <StatusBadge label="Live store metrics" tone="success" />
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-4">
            <p className="text-xs text-[#78827D]">Inventory cost valuation</p>
            <p className="mt-1 text-xl font-medium text-[#202824] tabular-nums">
              {formatINR(inventoryCostValue)}
            </p>
          </div>
          <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-4">
            <p className="text-xs text-[#78827D]">Inventory retail valuation</p>
            <p className="mt-1 text-xl font-medium text-[#202824] tabular-nums">
              {formatINR(inventoryRetailValue)}
            </p>
          </div>
          <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-4">
            <p className="text-xs text-[#78827D]">Collected vs pending khata</p>
            <p className="mt-1 text-xl font-medium text-[#202824] tabular-nums">
              {formatINR(totalCollected)} / {formatINR(totalPending)}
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
                ? products.slice(0, 6).map((p) => (
                    <tr key={p.id}>
                      <td className="px-4 py-2.5 font-medium text-[#202824]">{p.name}</td>
                      <td className="px-4 py-2.5 text-xs text-[#78827D]">{p.category}</td>
                      <td className="px-4 py-2.5 text-right text-xs tabular-nums">
                        {p.stockQuantity} {p.unit} ({formatINR(p.sellingPrice)})
                      </td>
                    </tr>
                  ))
                : orders.slice(0, 6).map((o) => (
                    <tr key={o.id}>
                      <td className="px-4 py-2.5 font-medium text-[#202824]">
                        {o.orderNumber} · {o.customerName}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-[#78827D]">
                        {o.paymentMethod.toUpperCase()} · {o.paymentStatus}
                      </td>
                      <td className="px-4 py-2.5 text-right text-xs font-medium tabular-nums">
                        {formatINR(o.totalAmount)}
                      </td>
                    </tr>
                  ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
