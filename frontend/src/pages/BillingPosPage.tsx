import * as React from "react";
import { Minus, Plus, Trash2, FileText, Mail } from "lucide-react";
import { useStore } from "@/context/StoreContext";
import { useToast } from "@/components/ui/toast";
import { formatINR } from "@/lib/format";
import { EmptyState, FilterBar, LoadingSkeleton, PageHeader, StatusBadge } from "@/components/shared";
import { Button } from "@/components/ui/button";
import type { Order, PaymentMethod, Product } from "@/types";

interface CartLine {
  product: Product;
  quantity: number;
}

export function BillingPosPage() {
  const { products, customers, createOrder, loading, error, refreshAll } = useStore();
  const { pushToast } = useToast();
  const [search, setSearch] = React.useState("");
  const [cart, setCart] = React.useState<CartLine[]>([]);
  const [customerId, setCustomerId] = React.useState<string>("walkin");
  const [discount, setDiscount] = React.useState<string>("0");
  const [paymentMethod, setPaymentMethod] = React.useState<PaymentMethod>("upi");
  const [lastOrder, setLastOrder] = React.useState<Order | null>(null);
  const [submitting, setSubmitting] = React.useState(false);

  const filteredProducts = products.filter(
    (p) =>
      p.name.toLowerCase().includes(search.toLowerCase()) ||
      p.sku.toLowerCase().includes(search.toLowerCase())
  );

  const addToCart = (product: Product) => {
    if (product.stockQuantity <= 0) {
      pushToast({ title: "Out of stock", description: product.name, tone: "warning" });
      return;
    }
    setCart((prev) => {
      const existing = prev.find((l) => l.product.id === product.id);
      if (existing) {
        if (existing.quantity + 1 > product.stockQuantity) {
          pushToast({
            title: "Stock limit reached",
            description: `Only ${product.stockQuantity} ${product.unit} available`,
            tone: "warning",
          });
          return prev;
        }
        return prev.map((l) =>
          l.product.id === product.id ? { ...l, quantity: l.quantity + 1 } : l
        );
      }
      return [...prev, { product, quantity: 1 }];
    });
  };

  const updateQty = (productId: string, delta: number) => {
    setCart((prev) =>
      prev
        .map((line) => {
          if (line.product.id !== productId) return line;
          const next = line.quantity + delta;
          if (next <= 0) return null;
          if (next > line.product.stockQuantity) return line;
          return { ...line, quantity: next };
        })
        .filter((x): x is CartLine => x !== null)
    );
  };

  const subtotal = cart.reduce((sum, l) => sum + l.product.sellingPrice * l.quantity, 0);
  const taxAmount = cart.reduce(
    (sum, l) => sum + (l.product.sellingPrice * l.quantity * l.product.taxRate) / 100,
    0
  );
  const discountVal = Math.min(subtotal, Math.max(0, Number(discount) || 0));
  const totalAmount = Math.max(0, Math.round((subtotal - discountVal + taxAmount) * 100) / 100);

  const handleConfirmSale = async () => {
    if (cart.length === 0 || submitting) return;
    setSubmitting(true);
    try {
      const created = await createOrder({
        customerId: customerId === "walkin" ? null : customerId,
        items: cart.map((l) => ({ productId: l.product.id, quantity: l.quantity })),
        discountAmount: discountVal,
        paymentMethod,
        source: "pos",
      });
      setLastOrder(created);
      setCart([]);
      setDiscount("0");
      pushToast({
        title: `Sale confirmed (${created.invoiceNumber})`,
        description: `Total ${formatINR(created.totalAmount, true)} · Stock updated`,
        tone: "success",
      });
    } catch (err) {
      pushToast({
        title: "Order failed",
        description: err instanceof Error ? err.message : "Could not complete sale",
        tone: "error",
      });
    } finally {
      setSubmitting(false);
    }
  };

  if (loading && products.length === 0) {
    return (
      <div className="space-y-4">
        <PageHeader title="Billing & POS" subtitle="Loading store catalogue" />
        <LoadingSkeleton rows={6} />
      </div>
    );
  }

  if (error && products.length === 0) {
    return (
      <div className="space-y-4">
        <PageHeader title="Billing & POS" />
        <EmptyState
          title="Unable to load POS catalogue"
          description={error}
          action={<Button onClick={() => void refreshAll()}>Retry</Button>}
        />
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        title="Billing & POS"
        subtitle="Fast counter billing with backend-verified totals, stock deduction, and PDF invoices"
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <FilterBar
            searchValue={search}
            onSearchChange={setSearch}
            searchPlaceholder="Search product or SKU to add"
            searchLabel="Search products for billing"
          />

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {filteredProducts.map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => addToCart(p)}
                className="flex items-center justify-between rounded-xl border border-[#E7EBE8] bg-white p-4 text-left transition-colors hover:border-[#327A68] hover:bg-[#FAFBF9]"
              >
                <div className="min-w-0 pr-3">
                  <p className="truncate text-sm font-medium text-[#202824]">{p.name}</p>
                  <p className="mt-0.5 text-xs text-[#78827D] tabular-nums">
                    {p.stockQuantity} {p.unit} left · GST {p.taxRate}%
                  </p>
                </div>
                <span className="shrink-0 text-sm font-medium text-[#327A68] tabular-nums">
                  {formatINR(p.sellingPrice, true)}
                </span>
              </button>
            ))}
          </div>
        </div>

        <aside className="flex flex-col justify-between rounded-xl border border-[#E7EBE8] bg-white p-5">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-[15px] font-medium text-[#202824]">Current bill</h2>
              <span className="text-xs text-[#78827D] tabular-nums">{cart.length} items</span>
            </div>

            <div>
              <label htmlFor="pos-customer" className="mb-1 block text-xs font-medium text-[#78827D]">
                Customer
              </label>
              <select
                id="pos-customer"
                value={customerId}
                onChange={(e) => setCustomerId(e.target.value)}
                className="h-9 w-full rounded-lg border border-[#E7EBE8] bg-white px-3 text-sm"
              >
                <option value="walkin">Walk-in Customer</option>
                {customers.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.phone})
                  </option>
                ))}
              </select>
            </div>

            {cart.length === 0 ? (
              <div className="rounded-lg border border-dashed border-[#D8DFDA] p-6 text-center text-xs text-[#78827D]">
                Select products on the left to build a bill.
              </div>
            ) : (
              <ul className="divide-y divide-[#E7EBE8]">
                {cart.map((line) => (
                  <li key={line.product.id} className="flex items-center justify-between gap-2 py-2.5">
                    <div className="min-w-0">
                      <p className="truncate text-xs font-medium text-[#202824]">{line.product.name}</p>
                      <p className="text-[11px] text-[#78827D] tabular-nums">
                        {formatINR(line.product.sellingPrice, true)} each
                      </p>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        aria-label={`Decrease ${line.product.name}`}
                        onClick={() => updateQty(line.product.id, -1)}
                        className="rounded border border-[#E7EBE8] p-1 hover:bg-[#F7F8F7]"
                      >
                        <Minus className="h-3 w-3" strokeWidth={1.5} />
                      </button>
                      <span className="w-6 text-center text-xs font-medium tabular-nums">
                        {line.quantity}
                      </span>
                      <button
                        type="button"
                        aria-label={`Increase ${line.product.name}`}
                        onClick={() => updateQty(line.product.id, 1)}
                        className="rounded border border-[#E7EBE8] p-1 hover:bg-[#F7F8F7]"
                      >
                        <Plus className="h-3 w-3" strokeWidth={1.5} />
                      </button>
                      <button
                        type="button"
                        aria-label={`Remove ${line.product.name}`}
                        onClick={() => updateQty(line.product.id, -line.quantity)}
                        className="rounded p-1 text-[#78827D] hover:text-[#8E3229]"
                      >
                        <Trash2 className="h-3.5 w-3.5" strokeWidth={1.5} />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}

            <div className="grid grid-cols-2 gap-3 border-t border-[#E7EBE8] pt-3">
              <div>
                <label htmlFor="pos-discount" className="mb-1 block text-xs text-[#78827D]">
                  Discount (₹)
                </label>
                <input
                  id="pos-discount"
                  type="number"
                  min="0"
                  value={discount}
                  onChange={(e) => setDiscount(e.target.value)}
                  className="h-9 w-full rounded-lg border border-[#E7EBE8] px-3 text-sm tabular-nums"
                />
              </div>
              <div>
                <label htmlFor="pos-method" className="mb-1 block text-xs text-[#78827D]">
                  Payment method
                </label>
                <select
                  id="pos-method"
                  value={paymentMethod}
                  onChange={(e) => setPaymentMethod(e.target.value as PaymentMethod)}
                  className="h-9 w-full rounded-lg border border-[#E7EBE8] bg-white px-3 text-sm"
                >
                  <option value="upi">UPI</option>
                  <option value="cash">Cash</option>
                  <option value="credit">Credit (Khata)</option>
                </select>
              </div>
            </div>

            <dl className="space-y-1.5 rounded-lg bg-[#F7F8F7] p-3 text-xs">
              <div className="flex justify-between">
                <dt className="text-[#78827D]">Subtotal</dt>
                <dd className="tabular-nums">{formatINR(subtotal, true)}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#78827D]">Applicable GST</dt>
                <dd className="tabular-nums">{formatINR(taxAmount, true)}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#78827D]">Discount</dt>
                <dd className="tabular-nums">-{formatINR(discountVal, true)}</dd>
              </div>
              <div className="flex justify-between border-t border-[#E7EBE8] pt-1.5 text-sm font-medium text-[#202824]">
                <dt>Grand total</dt>
                <dd className="tabular-nums">{formatINR(totalAmount, true)}</dd>
              </div>
            </dl>
          </div>

          <div className="mt-4 space-y-2">
            <Button
              className="w-full"
              disabled={cart.length === 0 || submitting}
              onClick={() => void handleConfirmSale()}
            >
              Confirm sale · {formatINR(totalAmount, true)}
            </Button>

            {lastOrder && (
              <div className="rounded-lg border border-[#D4E2DC] bg-[#EDF3F0] p-3 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-medium text-[#202824]">{lastOrder.invoiceNumber}</span>
                  <StatusBadge label={lastOrder.paymentStatus} tone="success" />
                </div>
                <div className="mt-2 flex gap-2">
                  {lastOrder.invoiceId && (
                    <a
                      href={`/api/v1/invoices/${lastOrder.invoiceId}/pdf`}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-[#E7EBE8] bg-white px-3 text-xs font-medium text-[#202824] hover:bg-[#F7F8F7]"
                    >
                      <FileText className="h-3.5 w-3.5" strokeWidth={1.5} />
                      PDF invoice
                    </a>
                  )}
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() =>
                      pushToast({
                        title: "Email invoice delivery",
                        description: "Email approval & SMTP/Resend adapter connects in Phase 5.",
                        tone: "info",
                      })
                    }
                  >
                    <Mail className="h-3.5 w-3.5" strokeWidth={1.5} />
                    Email
                  </Button>
                </div>
              </div>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}
