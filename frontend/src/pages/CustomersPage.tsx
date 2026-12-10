import * as React from "react";
import { useStore } from "@/context/StoreContext";
import { formatDateTime, formatINR } from "@/lib/format";
import { FilterBar, PageHeader, StatusBadge } from "@/components/shared";
import type { Customer } from "@/types";

export function CustomersPage() {
  const { customers, orders, callLogs } = useStore();
  const [search, setSearch] = React.useState("");
  const [selected, setSelected] = React.useState<Customer>(customers[0]);

  const filtered = customers.filter(
    (c) =>
      c.name.toLowerCase().includes(search.toLowerCase()) ||
      c.phone.toLowerCase().includes(search.toLowerCase())
  );

  const customerOrders = orders.filter((o) => o.customerId === selected?.id);
  const customerCalls = callLogs.filter((c) => c.customerId === selected?.id);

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

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <section className="rounded-xl border border-[#E7EBE8] bg-white p-3">
          <ul className="space-y-1">
            {filtered.map((c) => {
              const active = selected?.id === c.id;
              return (
                <li key={c.id}>
                  <button
                    type="button"
                    onClick={() => setSelected(c)}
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

        {selected && (
          <section className="space-y-5 rounded-xl border border-[#E7EBE8] bg-white p-6 lg:col-span-2">
            <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#E7EBE8] pb-4">
              <div>
                <h2 className="text-lg font-medium text-[#202824]">{selected.name}</h2>
                <p className="mt-0.5 text-xs text-[#78827D]">
                  {selected.phone} {selected.email ? `· ${selected.email}` : ""}
                </p>
                <p className="mt-1 text-xs text-[#78827D]">{selected.address}</p>
              </div>
              <div className="flex flex-wrap gap-2">
                <StatusBadge label={`Lang: ${selected.preferredLanguage.toUpperCase()}`} tone="info" />
                <StatusBadge
                  label={selected.callConsent ? "Call consent: Yes" : "Call consent: No"}
                  tone={selected.callConsent ? "success" : "neutral"}
                />
                <StatusBadge
                  label={selected.emailConsent ? "Email consent: Yes" : "Email consent: No"}
                  tone={selected.emailConsent ? "success" : "neutral"}
                />
              </div>
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3">
                <p className="text-xs text-[#78827D]">Total purchases</p>
                <p className="mt-1 text-lg font-medium text-[#202824] tabular-nums">
                  {formatINR(selected.totalSpent)}
                </p>
              </div>
              <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3">
                <p className="text-xs text-[#78827D]">Outstanding balance</p>
                <p className="mt-1 text-lg font-medium text-[#202824] tabular-nums">
                  {formatINR(selected.outstandingBalance)}
                </p>
              </div>
              <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3">
                <p className="text-xs text-[#78827D]">Total orders</p>
                <p className="mt-1 text-lg font-medium text-[#202824] tabular-nums">
                  {selected.orderCount}
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
              <div>
                <h3 className="mb-2 text-xs font-medium text-[#78827D]">Favourite products</h3>
                <ul className="space-y-1.5">
                  {selected.favouriteProducts.map((fav) => (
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
                  {selected.preferences.map((pref) => (
                    <li
                      key={pref.key}
                      className="rounded-lg border border-[#E7EBE8] px-3 py-2 text-xs"
                    >
                      <span className="text-[#78827D]">{pref.key}: </span>
                      <span className="font-medium text-[#202824]">{pref.value}</span>
                    </li>
                  ))}
                  {selected.memories.map((mem) => (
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
              {customerOrders.length === 0 ? (
                <p className="text-xs text-[#78827D]">No recent orders in current view.</p>
              ) : (
                <ul className="divide-y divide-[#E7EBE8] rounded-xl border border-[#E7EBE8]">
                  {customerOrders.map((ord) => (
                    <li key={ord.id} className="flex items-center justify-between px-3.5 py-2.5 text-xs">
                      <div>
                        <span className="font-mono-num font-medium text-[#202824]">
                          {ord.orderNumber}
                        </span>
                        <span className="ml-2 text-[#78827D]">{formatDateTime(ord.createdAt)}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="font-medium tabular-nums">{formatINR(ord.totalAmount)}</span>
                        <StatusBadge
                          label={ord.paymentStatus}
                          tone={ord.paymentStatus === "paid" ? "success" : "warning"}
                        />
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div>
              <h3 className="mb-2 text-xs font-medium text-[#78827D]">Communication & call history</h3>
              {customerCalls.length === 0 ? (
                <p className="text-xs text-[#78827D]">No call or email logs recorded yet.</p>
              ) : (
                <ul className="space-y-2">
                  {customerCalls.map((call) => (
                    <li key={call.id} className="rounded-lg border border-[#E7EBE8] p-3 text-xs">
                      <div className="flex items-center justify-between">
                        <span className="font-medium text-[#202824]">
                          Outbound call ({call.language.toUpperCase()})
                        </span>
                        <StatusBadge
                          label={call.isSimulated ? "Simulated" : "Live"}
                          tone="info"
                        />
                      </div>
                      <p className="mt-1 text-[#78827D]">{call.script}</p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
