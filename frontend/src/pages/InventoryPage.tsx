import * as React from "react";
import { useSearchParams } from "react-router-dom";
import { Plus, Pencil, Trash2 } from "lucide-react";
import { useStore } from "@/context/StoreContext";
import { useToast } from "@/components/ui/toast";
import { formatDate, formatDateTime, formatINR } from "@/lib/format";
import {
  DataTable,
  DropdownSelect,
  EmptyState,
  FilterBar,
  LoadingSkeleton,
  PageHeader,
  StatusBadge,
  type TableColumn,
} from "@/components/shared";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import type { Product } from "@/types";

export function InventoryPage() {
  const {
    products,
    movements,
    suppliers,
    loading,
    error,
    refreshAll,
    addProduct,
    updateProduct,
    deleteProduct,
  } = useStore();
  const { pushToast } = useToast();
  const [searchParams] = useSearchParams();
  const [search, setSearch] = React.useState(searchParams.get("q") ?? "");
  const [category, setCategory] = React.useState("all");
  const [lowStockOnly, setLowStockOnly] = React.useState(false);
  const [modalOpen, setModalOpen] = React.useState(false);
  const [editing, setEditing] = React.useState<Product | null>(null);
  const [submitting, setSubmitting] = React.useState(false);

  const [formState, setFormState] = React.useState({
    name: "",
    sku: "",
    category: "Staples",
    unit: "pcs",
    purchasePrice: "0",
    sellingPrice: "0",
    taxRate: "0",
    stockQuantity: "0",
    minStockLevel: "5",
    expiryDate: "",
    supplierId: "",
  });

  const categories = ["all", ...Array.from(new Set(products.map((p) => p.category)))];

  const filtered = products.filter((p) => {
    const q = search.toLowerCase();
    const matchesSearch =
      p.name.toLowerCase().includes(q) ||
      p.sku.toLowerCase().includes(q) ||
      p.aliases.some((a) => a.toLowerCase().includes(q));
    const matchesCat = category === "all" || p.category === category;
    const matchesLow = !lowStockOnly || p.stockQuantity <= p.minStockLevel;
    return matchesSearch && matchesCat && matchesLow;
  });

  const openCreate = () => {
    setEditing(null);
    setFormState({
      name: "",
      sku: "",
      category: "Staples",
      unit: "pcs",
      purchasePrice: "",
      sellingPrice: "",
      taxRate: "0",
      stockQuantity: "",
      minStockLevel: "5",
      expiryDate: "",
      supplierId: suppliers[0]?.id ?? "",
    });
    setModalOpen(true);
  };

  const openEdit = (p: Product) => {
    setEditing(p);
    setFormState({
      name: p.name,
      sku: p.sku,
      category: p.category,
      unit: p.unit,
      purchasePrice: String(p.purchasePrice),
      sellingPrice: String(p.sellingPrice),
      taxRate: String(p.taxRate),
      stockQuantity: String(p.stockQuantity),
      minStockLevel: String(p.minStockLevel),
      expiryDate: p.expiryDate ?? "",
      supplierId: p.supplierId ?? "",
    });
    setModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const payload = {
        name: formState.name.trim(),
        sku: formState.sku.trim(),
        category: formState.category,
        unit: formState.unit,
        purchasePrice: Math.max(0, Number(formState.purchasePrice) || 0),
        sellingPrice: Math.max(0, Number(formState.sellingPrice) || 0),
        taxRate: Math.max(0, Number(formState.taxRate) || 0),
        stockQuantity: Math.max(0, Number(formState.stockQuantity) || 0),
        minStockLevel: Math.max(0, Number(formState.minStockLevel) || 0),
        expiryDate: formState.expiryDate || null,
        supplierId: formState.supplierId,
      };
      if (editing) {
        await updateProduct(editing.id, payload);
        pushToast({ title: "Product updated", description: payload.name, tone: "success" });
      } else {
        await addProduct(payload);
        pushToast({ title: "Product added", description: payload.name, tone: "success" });
      }
      setModalOpen(false);
    } catch (err) {
      pushToast({
        title: "Save failed",
        description: err instanceof Error ? err.message : "Could not save product",
        tone: "error",
      });
    } finally {
      setSubmitting(false);
    }
  };

  const columns: TableColumn<Product>[] = [
    {
      key: "name",
      header: "Product",
      render: (p) => (
        <div>
          <p className="font-medium text-[#202824]">{p.name}</p>
          <p className="font-mono-num text-[11px] text-[#78827D]">{p.sku}</p>
        </div>
      ),
    },
    {
      key: "category",
      header: "Category",
      render: (p) => <span className="text-xs text-[#78827D]">{p.category}</span>,
    },
    {
      key: "cost",
      header: "Purchase",
      align: "right",
      render: (p) => <span className="tabular-nums">{formatINR(p.purchasePrice, true)}</span>,
    },
    {
      key: "sell",
      header: "Selling",
      align: "right",
      render: (p) => <span className="font-medium tabular-nums">{formatINR(p.sellingPrice, true)}</span>,
    },
    {
      key: "stock",
      header: "Stock",
      align: "right",
      render: (p) => {
        const isLow = p.stockQuantity <= p.minStockLevel;
        return (
          <StatusBadge
            label={`${p.stockQuantity} ${p.unit}`}
            tone={isLow ? (p.stockQuantity <= 5 ? "danger" : "warning") : "success"}
          />
        );
      },
    },
    {
      key: "expiry",
      header: "Expiry",
      render: (p) => (
        <span className="text-xs text-[#78827D]">
          {p.expiryDate ? formatDate(p.expiryDate) : "No expiry"}
        </span>
      ),
    },
    {
      key: "supplier",
      header: "Supplier",
      render: (p) => <span className="text-xs text-[#78827D]">{p.supplierName}</span>,
    },
    {
      key: "actions",
      header: "Actions",
      align: "right",
      render: (p) => (
        <div className="inline-flex items-center gap-1">
          <button
            type="button"
            aria-label={`Edit ${p.name}`}
            onClick={() => openEdit(p)}
            className="rounded-md p-1.5 text-[#78827D] hover:bg-[#EDF3F0] hover:text-[#202824]"
          >
            <Pencil className="h-3.5 w-3.5" strokeWidth={1.5} />
          </button>
          <button
            type="button"
            aria-label={`Delete ${p.name}`}
            onClick={async () => {
              await deleteProduct(p.id);
              pushToast({ title: "Product removed", description: p.name, tone: "info" });
            }}
            className="rounded-md p-1.5 text-[#78827D] hover:bg-[#F8E9E7] hover:text-[#8E3229]"
          >
            <Trash2 className="h-3.5 w-3.5" strokeWidth={1.5} />
          </button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Inventory"
        subtitle="Manage store catalogue, stock thresholds, expiry dates, and stock movements"
        actions={
          <Button onClick={openCreate}>
            <Plus className="h-4 w-4" strokeWidth={1.5} />
            Add product
          </Button>
        }
      />

      <FilterBar
        searchValue={search}
        onSearchChange={setSearch}
        searchPlaceholder="Search product name, SKU, or alias"
        searchLabel="Search inventory"
      >
        <DropdownSelect
          label="Filter by category"
          value={category}
          onChange={setCategory}
          options={categories.map((c) => ({ value: c, label: c === "all" ? "All categories" : c }))}
        />
        <Button
          variant={lowStockOnly ? "primary" : "secondary"}
          size="md"
          onClick={() => setLowStockOnly((v) => !v)}
        >
          Low stock only
        </Button>
      </FilterBar>

      {loading && products.length === 0 ? (
        <LoadingSkeleton rows={6} />
      ) : error && products.length === 0 ? (
        <EmptyState
          title="Unable to load inventory"
          description={error}
          action={<Button onClick={() => void refreshAll()}>Retry</Button>}
        />
      ) : (
        <DataTable
          caption="Product inventory catalogue"
          columns={columns}
          rows={filtered}
          rowKey={(p) => p.id}
        />
      )}

      <section className="rounded-xl border border-[#E7EBE8] bg-white p-5">
        <h2 className="mb-3 text-[15px] font-medium text-[#202824]">Stock movement history</h2>
        {movements.length === 0 ? (
          <p className="text-xs text-[#78827D]">No stock movements recorded yet.</p>
        ) : (
          <ul className="divide-y divide-[#E7EBE8]">
            {movements.slice(0, 8).map((mov) => (
              <li key={mov.id} className="flex flex-wrap items-center justify-between gap-3 py-2.5 text-sm">
                <div>
                  <p className="font-medium text-[#202824]">{mov.productName}</p>
                  <p className="text-xs text-[#78827D]">
                    {mov.note} · {mov.reference} · {formatDateTime(mov.createdAt)}
                  </p>
                </div>
                <div className="flex items-center gap-3 tabular-nums">
                  <StatusBadge
                    label={`${mov.quantityDelta > 0 ? "+" : ""}${mov.quantityDelta}`}
                    tone={mov.quantityDelta > 0 ? "success" : "warning"}
                  />
                  <span className="text-xs text-[#78827D]">
                    {mov.stockBefore} → {mov.stockAfter}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <Dialog open={modalOpen} onOpenChange={setModalOpen}>
        <DialogContent
          title={editing ? "Edit product" : "Add product"}
          description="All stock levels are validated to prevent negative inventory."
        >
          <form onSubmit={handleSubmit} className="space-y-3">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label htmlFor="prod-name" className="mb-1 block text-xs font-medium text-[#202824]">
                  Product name
                </label>
                <input
                  id="prod-name"
                  required
                  value={formState.name}
                  onChange={(e) => setFormState((s) => ({ ...s, name: e.target.value }))}
                  className="h-9 w-full rounded-lg border border-[#E7EBE8] px-3 text-sm"
                />
              </div>
              <div>
                <label htmlFor="prod-sku" className="mb-1 block text-xs font-medium text-[#202824]">
                  SKU
                </label>
                <input
                  id="prod-sku"
                  required
                  value={formState.sku}
                  onChange={(e) => setFormState((s) => ({ ...s, sku: e.target.value }))}
                  className="h-9 w-full rounded-lg border border-[#E7EBE8] px-3 text-sm"
                />
              </div>
              <div>
                <label htmlFor="prod-cat" className="mb-1 block text-xs font-medium text-[#202824]">
                  Category
                </label>
                <input
                  id="prod-cat"
                  required
                  value={formState.category}
                  onChange={(e) => setFormState((s) => ({ ...s, category: e.target.value }))}
                  className="h-9 w-full rounded-lg border border-[#E7EBE8] px-3 text-sm"
                />
              </div>
              <div>
                <label htmlFor="prod-unit" className="mb-1 block text-xs font-medium text-[#202824]">
                  Unit
                </label>
                <select
                  id="prod-unit"
                  value={formState.unit}
                  onChange={(e) => setFormState((s) => ({ ...s, unit: e.target.value }))}
                  className="h-9 w-full rounded-lg border border-[#E7EBE8] bg-white px-3 text-sm"
                >
                  <option value="pcs">pcs</option>
                  <option value="pack">pack</option>
                  <option value="litre">litre</option>
                  <option value="kg">kg</option>
                  <option value="cup">cup</option>
                  <option value="jar">jar</option>
                </select>
              </div>
              <div>
                <label htmlFor="prod-buy" className="mb-1 block text-xs font-medium text-[#202824]">
                  Purchase price (₹)
                </label>
                <input
                  id="prod-buy"
                  type="number"
                  step="0.01"
                  min="0"
                  required
                  value={formState.purchasePrice}
                  onChange={(e) => setFormState((s) => ({ ...s, purchasePrice: e.target.value }))}
                  className="h-9 w-full rounded-lg border border-[#E7EBE8] px-3 text-sm"
                />
              </div>
              <div>
                <label htmlFor="prod-sell" className="mb-1 block text-xs font-medium text-[#202824]">
                  Selling price (₹)
                </label>
                <input
                  id="prod-sell"
                  type="number"
                  step="0.01"
                  min="0"
                  required
                  value={formState.sellingPrice}
                  onChange={(e) => setFormState((s) => ({ ...s, sellingPrice: e.target.value }))}
                  className="h-9 w-full rounded-lg border border-[#E7EBE8] px-3 text-sm"
                />
              </div>
              <div>
                <label htmlFor="prod-stock" className="mb-1 block text-xs font-medium text-[#202824]">
                  Stock quantity
                </label>
                <input
                  id="prod-stock"
                  type="number"
                  step="0.5"
                  min="0"
                  required
                  value={formState.stockQuantity}
                  onChange={(e) => setFormState((s) => ({ ...s, stockQuantity: e.target.value }))}
                  className="h-9 w-full rounded-lg border border-[#E7EBE8] px-3 text-sm"
                />
              </div>
              <div>
                <label htmlFor="prod-min" className="mb-1 block text-xs font-medium text-[#202824]">
                  Minimum stock level
                </label>
                <input
                  id="prod-min"
                  type="number"
                  min="0"
                  required
                  value={formState.minStockLevel}
                  onChange={(e) => setFormState((s) => ({ ...s, minStockLevel: e.target.value }))}
                  className="h-9 w-full rounded-lg border border-[#E7EBE8] px-3 text-sm"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-3">
              <Button variant="secondary" onClick={() => setModalOpen(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={submitting}>
                {editing ? "Save changes" : "Add product"}
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}
