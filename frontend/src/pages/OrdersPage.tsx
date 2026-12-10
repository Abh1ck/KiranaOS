import * as React from "react";
import { useStore } from "@/context/StoreContext";
import { formatDateTime, formatINR } from "@/lib/format";
import {
  DataTable,
  DropdownSelect,
  FilterBar,
  PageHeader,
  StatusBadge,
  type TableColumn,
} from "@/components/shared";
import { Dialog, DrawerContent } from "@/components/ui/dialog";
import type { Order, PaymentStatus } from "@/types";

export function OrdersPage() {
  const { orders } = useStore();
  const [search, setSearch] = React.useState("");
  const [paymentFilter, setPaymentFilter] = React.useState<"all" | PaymentStatus>("all");
  const [selectedOrder, setSelectedOrder] = React.useState<Order | null>(null);

  const filtered = orders.filter((o) => {
    const matchesSearch =
      o.orderNumber.toLowerCase().includes(search.toLowerCase()) ||
      o.customerName.toLowerCase().includes(search.toLowerCase());
    const matchesPay = paymentFilter === "all" || o.paymentStatus === paymentFilter;
    return matchesSearch && matchesPay;
  });

  const columns: TableColumn<Order>[] = [
    {
      key: "orderNumber",
      header: "Order ID",
      render: (o) => <span className="font-mono-num text-xs font-medium">{o.orderNumber}</span>,
    },
    {
      key: "customer",
      header: "Customer",
      render: (o) => <span className="font-medium">{o.customerName}</span>,
    },
    {
      key: "items",
      header: "Items",
      render: (o) => (
        <span className="text-xs text-[#78827D]">
          {o.items.map((i) => `${i.quantity}x ${i.productName}`).join(", ")}
        </span>
      ),
    },
    {
      key: "total",
      header: "Total",
      align: "right",
      render: (o) => <span className="font-medium tabular-nums">{formatINR(o.totalAmount)}</span>,
    },
    {
      key: "payment",
      header: "Payment",
      render: (o) => (
        <StatusBadge
          label={`${o.paymentStatus} (${o.paymentMethod.toUpperCase()})`}
          tone={
            o.paymentStatus === "paid"
              ? "success"
              : o.paymentStatus === "pending"
                ? "warning"
                : "danger"
          }
        />
      ),
    },
    {
      key: "status",
      header: "Order status",
      render: (o) => (
        <StatusBadge
          label={o.status}
          tone={o.status === "completed" ? "success" : o.status === "confirmed" ? "info" : "neutral"}
        />
      ),
    },
    {
      key: "date",
      header: "Date & time",
      render: (o) => <span className="text-xs text-[#78827D]">{formatDateTime(o.createdAt)}</span>,
    },
  ];

  return (
    <div>
      <PageHeader
        title="Orders"
        subtitle="Track counter bills, AI assistant orders, and credit settlements"
      />

      <FilterBar
        searchValue={search}
        onSearchChange={setSearch}
        searchPlaceholder="Search order ID or customer"
        searchLabel="Search orders"
      >
        <DropdownSelect<"all" | PaymentStatus>
          label="Filter by payment status"
          value={paymentFilter}
          onChange={setPaymentFilter}
          options={[
            { value: "all", label: "All payments" },
            { value: "paid", label: "Paid" },
            { value: "pending", label: "Pending" },
            { value: "unpaid", label: "Unpaid" },
          ]}
        />
      </FilterBar>

      <DataTable
        caption="Store orders"
        columns={columns}
        rows={filtered}
        rowKey={(o) => o.id}
        onRowClick={(o) => setSelectedOrder(o)}
      />

      <Dialog open={Boolean(selectedOrder)} onOpenChange={(open) => !open && setSelectedOrder(null)}>
        {selectedOrder && (
          <DrawerContent
            title={selectedOrder.orderNumber}
            subtitle={`${selectedOrder.customerName} · ${formatDateTime(selectedOrder.createdAt)}`}
          >
            <div className="space-y-5">
              <div className="flex items-center gap-2">
                <StatusBadge label={`Order: ${selectedOrder.status}`} tone="info" />
                <StatusBadge
                  label={`Payment: ${selectedOrder.paymentStatus}`}
                  tone={selectedOrder.paymentStatus === "paid" ? "success" : "warning"}
                />
                <StatusBadge label={`Source: ${selectedOrder.source}`} tone="neutral" />
              </div>

              <div>
                <h3 className="mb-2 text-xs font-medium text-[#78827D]">Line items</h3>
                <ul className="divide-y divide-[#E7EBE8] rounded-xl border border-[#E7EBE8]">
                  {selectedOrder.items.map((item) => (
                    <li key={item.productId} className="flex items-center justify-between px-3.5 py-2.5 text-sm">
                      <div>
                        <p className="font-medium text-[#202824]">{item.productName}</p>
                        <p className="text-xs text-[#78827D] tabular-nums">
                          {item.quantity} {item.unit} × {formatINR(item.unitPrice)}
                        </p>
                      </div>
                      <span className="font-medium tabular-nums">{formatINR(item.lineTotal)}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <dl className="space-y-2 rounded-xl border border-[#E7EBE8] bg-[#F7F8F7] p-4 text-sm">
                <div className="flex justify-between">
                  <dt className="text-[#78827D]">Subtotal</dt>
                  <dd className="tabular-nums">{formatINR(selectedOrder.subtotal)}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[#78827D]">Discount</dt>
                  <dd className="tabular-nums">-{formatINR(selectedOrder.discountAmount)}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[#78827D]">Tax</dt>
                  <dd className="tabular-nums">{formatINR(selectedOrder.taxAmount)}</dd>
                </div>
                <div className="flex justify-between border-t border-[#E7EBE8] pt-2 font-medium">
                  <dt>Total</dt>
                  <dd className="tabular-nums">{formatINR(selectedOrder.totalAmount)}</dd>
                </div>
              </dl>
            </div>
          </DrawerContent>
        )}
      </Dialog>
    </div>
  );
}
