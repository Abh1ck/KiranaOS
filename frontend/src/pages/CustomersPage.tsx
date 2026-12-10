import * as React from "react";
import { useStore } from "@/context/StoreContext";
import { api, type CustomerDetailPayload } from "@/lib/api";
import { formatDateTime, formatINR } from "@/lib/format";
import {
  EmptyState,
  FilterBar,
  LoadingSkeleton,
  PageHeader,
  StatusBadge,
} from "@/components/shared";
import { Button } from "@/components/ui/button";

export function CustomersPage() {
  const { customers, loading, error, refreshAll } = useStore();
  const [search, setSearch] = React.useState("");
  const [selectedId, setSelectedId] = React.useState<string>("");
  const [detail, setDetail] = React.useState<CustomerDetailPayload | null>(null);
  const [detailLoading, setDetailLoading] = React.useState(false);

  const filtered = customers.filter(
    (c) =>
      c.name.toLowerCase().includes(search.toLowerCase()) ||
      c.phone.toLowerCase().includes(search.toLowerCase())
  );

  React.useEffect(() => {
    if (!selectedId && customers.length > 0) {
      setSelectedId(customers[0].id);
    }
  }, [customers, selectedId]);

  React.useEffect(() => {
    if (!selectedId) return;
    let cancelled = false;
    setDetailLoading(true);
    api
      .getCustomerDetail(selectedId)
      .then((d) => {
        if (!cancelled) setDetail(d);
      })
      .catch(() => {
        if (!cancelled) setDetail(null);
      })
      .finally(() => {
        if (!cancelled) setDetailLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedId]);

  return (
    <div>
      <PageHeader
        title="Customers"
        subtitle="Customer profiles, language preferences, purchase memory, and khata balances"
      />

      <FilterBar
        searchValue={search}
        onSearchChange={setSearch}
        searchPlaceholder="Search customer name or phone"
        searchLabel="Search customers"
      />

      {loading && customers.length === 0 ? (
        <LoadingSkeleton rows={5} />
      ) : error && customers.length === 0 ? (
        <EmptyState
          title="Unable to load customers"
          description={error}
          action={<Button onClick={() => void refreshAll()}>Retry</Button>}
        />
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <section className="rounded-xl border border-[#E7EBE8] bg-white p-3">
            <ul className="space-y-1">
              {filtered.map((c) => {
                const active = selectedId === c.id;
                return (
                  <li key={c.id}>
                    <button
                      type="button"
                      onClick={() => setSelectedId(c.id)}
                      className={`w-full rounded-lg p-3 text-left transition-colors ${
                        active ? "bg-[#EDF3F0]" : "hover:bg-[#F7F8F7]"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-medium text-[#202824]">{c.name}</span>
                        <StatusBadge
                          label={c.outstandingBalance > 0 ? formatINR(c.outstandingBalance) : "Settled"}
                          tone={c.outstandingBalance > 0 ? "warning" : "success"}
                        />
                      </div>
                      <p className="mt-0.5 text-xs text-[#78827D]">{c.phone}</p>
                    </button>
                  </li>
                );
              })}
            </ul>
          </section>

          <section className="space-y-5 rounded-xl border border-[#E7EBE8] bg-white p-6 lg:col-span-2">
            {detailLoading && !detail ? (
              <LoadingSkeleton rows={6} />
            ) : !detail ? (
              <EmptyState title="Select a customer" description="Choose a customer from the directory to view full history." />
            ) : (
              <>
                <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#E7EBE8] pb-4">
                  <div>
                    <h2 className="text-lg font-medium text-[#202824]">{detail.name}</h2>
                    <p className="mt-0.5 text-xs text-[#78827D]">
                      {detail.phone} {detail.email ? `· ${detail.email}` : ""}
                    </p>
                    <p className="mt-1 text-xs text-[#78827D]">{detail.address}</p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <StatusBadge label={`Lang: ${detail.preferredLanguage.toUpperCase()}`} tone="info" />
                    <StatusBadge
                      label={detail.callConsent ? "Call consent: Yes" : "Call consent: No"}
                      tone={detail.callConsent ? "success" : "neutral"}
                    />
                    <StatusBadge
                      label={detail.emailConsent ? "Email consent: Yes" : "Email consent: No"}
                      tone={detail.emailConsent ? "success" : "neutral"}
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                  <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3">
                    <p className="text-xs text-[#78827D]">Total purchases</p>
                    <p className="mt-1 text-lg font-medium text-[#202824] tabular-nums">
                      {formatINR(detail.totalSpent)}
                    </p>
                  </div>
                  <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3">
                    <p className="text-xs text-[#78827D]">Outstanding balance</p>
                    <p className="mt-1 text-lg font-medium text-[#202824] tabular-nums">
                      {formatINR(detail.outstandingBalance)}
                    </p>
                  </div>
                  <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3">
                    <p className="text-xs text-[#78827D]">Total orders</p>
                    <p className="mt-1 text-lg font-medium text-[#202824] tabular-nums">
                      {detail.orderCount}
                    </p>
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
                  <div>
                    <h3 className="mb-2 text-xs font-medium text-[#78827D]">Favourite products</h3>
                    <ul className="space-y-1.5">
                      {detail.favouriteProducts.map((fav) => (
                        <li
                          key={fav.name}
                          className="flex items-center justify-between rounded-lg border border-[#E7EBE8] px-3 py-2 text-xs"
                        >
                          <span className="font-medium text-[#202824]">{fav.name}</span>
                          <span className="text-[#78827D] tabular-nums">{fav.count} orders</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div>
                    <h3 className="mb-2 text-xs font-medium text-[#78827D]">Saved preferences & memory</h3>
                    <ul className="space-y-1.5">
                      {detail.preferences.map((pref) => (
                        <li key={pref.key} className="rounded-lg border border-[#E7EBE8] px-3 py-2 text-xs">
                          <span className="text-[#78827D]">{pref.key}: </span>
                          <span className="font-medium text-[#202824]">{pref.value}</span>
                        </li>
                      ))}
                      {detail.memories.map((mem) => (
                        <li
                          key={mem.id}
                          className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] px-3 py-2 text-xs text-[#202824]"
                        >
                          {mem.content}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>

                <div>
                  <h3 className="mb-2 text-xs font-medium text-[#78827D]">Purchase history</h3>
                  <ul className="divide-y divide-[#E7EBE8] rounded-xl border border-[#E7EBE8]">
                    {detail.recentOrders.slice(0, 6).map((ord) => (
                      <li key={ord.id} className="flex items-center justify-between px-3.5 py-2.5 text-xs">
                        <div>
                          <span className="font-mono-num font-medium text-[#202824]">
                            {ord.orderNumber}
                          </span>
                          <span className="ml-2 text-[#78827D]">{formatDateTime(ord.createdAt)}</span>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="font-medium tabular-nums">{formatINR(ord.totalAmount, true)}</span>
                          <StatusBadge
                            label={ord.paymentStatus}
                            tone={ord.paymentStatus === "paid" ? "success" : "warning"}
                          />
                        </div>
                      </li>
                    ))}
                  </ul>
                </div>
              </>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
