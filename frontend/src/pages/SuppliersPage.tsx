import * as React from "react";
import { useStore } from "@/context/StoreContext";
import { useToast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import { formatDate, formatINR } from "@/lib/format";
import {
  ConfirmationPanel,
  EmptyState,
  LoadingSkeleton,
  PageHeader,
  StatusBadge,
} from "@/components/shared";
import { Button } from "@/components/ui/button";

export function SuppliersPage() {
  const { suppliers, products, purchaseOrders, approvePurchaseOrder, loading, error, refreshAll } =
    useStore();
  const { pushToast } = useToast();
  const [selectedSupplierId, setSelectedSupplierId] = React.useState("");
  const [suggestions, setSuggestions] = React.useState<any[]>([]);

  React.useEffect(() => {
    if (!selectedSupplierId && suppliers.length > 0) {
      setSelectedSupplierId(suppliers[0].id);
    }
  }, [suppliers, selectedSupplierId]);

  React.useEffect(() => {
    api
      .getReorderSuggestions()
      .then(setSuggestions)
      .catch(() => setSuggestions([]));
  }, [products]);

  const selectedSupplier = suppliers.find((s) => s.id === selectedSupplierId);
  const suppliedProducts = products.filter((p) => p.supplierId === selectedSupplierId);

  if (loading && suppliers.length === 0) {
    return (
      <div className="space-y-6">
        <PageHeader title="Supplier Management" subtitle="Loading suppliers and purchase orders" />
        <LoadingSkeleton rows={5} />
      </div>
    );
  }

  if (error && suppliers.length === 0) {
    return (
      <div className="space-y-6">
        <PageHeader title="Supplier Management" />
        <EmptyState
          title="Unable to load suppliers"
          description={error}
          action={<Button onClick={() => void refreshAll()}>Retry</Button>}
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Supplier Management"
        subtitle="Supplier directory, velocity-based reorder recommendations, and approval-gated POs"
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <section className="rounded-xl border border-[#E7EBE8] bg-white p-4 space-y-2">
          <h2 className="px-1 text-sm font-medium text-[#202824]">Suppliers</h2>
          <ul className="space-y-1">
            {suppliers.map((sup) => (
              <li key={sup.id}>
                <button
                  type="button"
                  onClick={() => setSelectedSupplierId(sup.id)}
                  className={`w-full rounded-lg p-3 text-left transition-colors ${
                    selectedSupplierId === sup.id ? "bg-[#EDF3F0]" : "hover:bg-[#F7F8F7]"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-medium text-[#202824]">{sup.name}</span>
                    {sup.pendingOrdersCount > 0 && (
                      <StatusBadge label={`${sup.pendingOrdersCount} pending`} tone="warning" />
                    )}
                  </div>
                  <p className="mt-0.5 text-xs text-[#78827D]">
                    {sup.contactPerson} · Lead time {sup.leadTimeDays}d
                  </p>
                </button>
              </li>
            ))}
          </ul>
        </section>

        {selectedSupplier && (
          <section className="rounded-xl border border-[#E7EBE8] bg-white p-5 space-y-4 lg:col-span-2">
            <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#E7EBE8] pb-4">
              <div>
                <h2 className="text-base font-medium text-[#202824]">{selectedSupplier.name}</h2>
                <p className="mt-0.5 text-xs text-[#78827D]">
                  {selectedSupplier.contactPerson} · {selectedSupplier.phone} · {selectedSupplier.email}
                </p>
              </div>
              <span className="text-xs text-[#78827D]">
                Last order: {selectedSupplier.lastOrderDate ? formatDate(selectedSupplier.lastOrderDate) : "None"}
              </span>
            </div>

            <div>
              <h3 className="mb-2 text-xs font-medium text-[#78827D]">Supplied products</h3>
              <ul className="divide-y divide-[#E7EBE8] rounded-xl border border-[#E7EBE8]">
                {suppliedProducts.map((p) => (
                  <li key={p.id} className="flex items-center justify-between px-3.5 py-2.5 text-xs">
                    <div>
                      <p className="font-medium text-[#202824]">{p.name}</p>
                      <p className="text-[#78827D]">
                        Stock: {p.stockQuantity} {p.unit} (Min {p.minStockLevel})
                      </p>
                    </div>
                    <span className="font-medium tabular-nums">
                      Cost {formatINR(p.purchasePrice, true)}
                    </span>
                  </li>
                ))}
              </ul>
            </div>

            <div>
              <h3 className="mb-2 text-xs font-medium text-[#78827D]">
                Reorder recommendations (based on 14-day sales velocity)
              </h3>
              <ul className="space-y-2">
                {suggestions.map((rec) => (
                  <li
                    key={rec.product_id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] px-3.5 py-2.5 text-xs"
                  >
                    <div>
                      <p className="font-medium text-[#202824]">{rec.product_name}</p>
                      <p className="text-[#78827D]">
                        Supplier: {rec.supplier_name} · Current {rec.current_stock} {rec.unit} · Avg {rec.avg_daily_sales_14d}/day
                      </p>
                    </div>
                    <StatusBadge label={`Suggest +${rec.suggested_qty} ${rec.unit}`} tone="warning" />
                  </li>
                ))}
              </ul>
            </div>
          </section>
        )}
      </div>

      <section className="rounded-xl border border-[#E7EBE8] bg-white p-5 space-y-4">
        <h2 className="text-[15px] font-medium text-[#202824]">Purchase orders & drafted messages</h2>
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {purchaseOrders.map((po) => (
            <div key={po.id} className="rounded-xl border border-[#E7EBE8] p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-mono-num text-xs font-medium text-[#202824]">{po.poNumber}</p>
                  <p className="text-sm font-medium text-[#202824]">{po.supplierName}</p>
                </div>
                <StatusBadge
                  label={po.status}
                  tone={po.status === "sent" || po.status === "received" ? "success" : "warning"}
                />
              </div>

              <p className="mt-2 rounded-lg bg-[#F7F8F7] p-3 text-xs text-[#535D58]">
                "{po.draftMessage}"
              </p>

              {po.status === "draft" ? (
                <ConfirmationPanel
                  title="Approve supplier reorder message"
                  summary="Messages are never sent to suppliers without merchant approval."
                  details={[
                    { label: "Supplier", value: po.supplierName },
                    { label: "Estimated Total", value: formatINR(po.totalAmount) },
                  ]}
                  status="pending"
                  approveLabel="Approve & send PO"
                  onApprove={async () => {
                    await approvePurchaseOrder(po.id);
                    pushToast({
                      title: `${po.poNumber} approved`,
                      description: `Updated status to sent for ${po.supplierName}`,
                      tone: "success",
                    });
                  }}
                  onReject={() =>
                    pushToast({ title: "Draft kept", description: "PO remains in draft.", tone: "info" })
                  }
                />
              ) : (
                <p className="mt-3 text-xs text-[#78827D] tabular-nums">
                  Total value: {formatINR(po.totalAmount)} · Status: {po.status}
                </p>
              )}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
