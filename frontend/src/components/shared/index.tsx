import * as React from "react";
import * as DropdownMenuPrimitive from "@radix-ui/react-dropdown-menu";
import { Check, ChevronDown, Search, ShieldCheck } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";

export function PageHeader({
  title,
  subtitle,
  actions,
}: {
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <h1 className="text-2xl font-medium tracking-[-0.015em] text-[#202824]">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-[#78827D]">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function KpiCard({
  label,
  value,
  comparison,
  tone = "neutral",
}: {
  label: string;
  value: string;
  comparison: string;
  tone?: "neutral" | "positive" | "warning" | "danger";
}) {
  const deltaColor =
    tone === "positive"
      ? "text-[#296556]"
      : tone === "warning"
        ? "text-[#8A6116]"
        : tone === "danger"
          ? "text-[#9A382F]"
          : "text-[#78827D]";

  return (
    <div className="rounded-xl border border-[#E7EBE8] bg-white p-5">
      <p className="text-[13px] font-normal text-[#78827D]">{label}</p>
      <p className="mt-2 text-[28px] font-medium leading-none tracking-[-0.02em] text-[#202824] tabular-nums">
        {value}
      </p>
      <p className={cn("mt-2.5 text-xs font-normal", deltaColor)}>{comparison}</p>
    </div>
  );
}

export type BadgeTone = "neutral" | "success" | "info" | "warning" | "danger";

const badgeStyles: Record<BadgeTone, string> = {
  neutral: "bg-[#F1F3F2] text-[#535D58]",
  success: "bg-[#EDF3F0] text-[#296556]",
  info: "bg-[#EAF1F8] text-[#355A82]",
  warning: "bg-[#F5EBD6] text-[#7B5614]",
  danger: "bg-[#F8E9E7] text-[#8E3229]",
};

export function StatusBadge({
  label,
  tone = "neutral",
  className,
}: {
  label: string;
  tone?: BadgeTone;
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium whitespace-nowrap",
        badgeStyles[tone],
        className
      )}
    >
      {label}
    </span>
  );
}

export function ChartContainer({
  title,
  subtitle,
  action,
  children,
  className,
}: {
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section className={cn("rounded-xl border border-[#E7EBE8] bg-white p-5", className)}>
      <div className="mb-4 flex items-start justify-between gap-4">
        <div>
          <h2 className="text-[15px] font-medium text-[#202824]">{title}</h2>
          {subtitle && <p className="mt-0.5 text-xs text-[#78827D]">{subtitle}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}

export function FilterBar({
  searchValue,
  onSearchChange,
  searchPlaceholder = "Search",
  searchLabel = "Search records",
  children,
}: {
  searchValue: string;
  onSearchChange: (val: string) => void;
  searchPlaceholder?: string;
  searchLabel?: string;
  children?: React.ReactNode;
}) {
  const inputId = React.useId();
  return (
    <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div role="search" className="relative w-full sm:max-w-xs">
        <label htmlFor={inputId} className="sr-only">
          {searchLabel}
        </label>
        <Search
          className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#78827D]"
          strokeWidth={1.5}
          aria-hidden="true"
        />
        <input
          id={inputId}
          type="search"
          value={searchValue}
          onChange={(e) => onSearchChange(e.target.value)}
          placeholder={searchPlaceholder}
          autoCorrect="off"
          autoCapitalize="none"
          spellCheck={false}
          className="h-9 w-full rounded-lg border border-[#E7EBE8] bg-white pl-9 pr-3 text-sm text-[#202824] placeholder:text-[#78827D] focus-visible:outline-2 focus-visible:outline-offset-0 focus-visible:outline-[#327A68]"
        />
      </div>
      {children && <div className="flex flex-wrap items-center gap-2">{children}</div>}
    </div>
  );
}

export interface TableColumn<T> {
  key: string;
  header: string;
  align?: "left" | "right";
  render: (row: T) => React.ReactNode;
}

export function DataTable<T>({
  caption,
  columns,
  rows,
  rowKey,
  onRowClick,
  emptyTitle = "No records found",
  emptyDescription = "Adjust your filters or add a new entry to get started.",
}: {
  caption: string;
  columns: TableColumn<T>[];
  rows: T[];
  rowKey: (row: T) => string;
  onRowClick?: (row: T) => void;
  emptyTitle?: string;
  emptyDescription?: string;
}) {
  if (rows.length === 0) {
    return <EmptyState title={emptyTitle} description={emptyDescription} />;
  }

  return (
    <div
      tabIndex={0}
      role="region"
      aria-label={caption}
      className="overflow-x-auto rounded-xl border border-[#E7EBE8] bg-white focus-visible:outline-2 focus-visible:outline-[#327A68]"
    >
      <table className="w-full border-collapse text-left text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead className="sticky top-0 z-10 border-b border-[#E7EBE8] bg-[#F7F8F7]">
          <tr>
            {columns.map((col) => (
              <th
                key={col.key}
                scope="col"
                className={cn(
                  "px-4 py-3 text-xs font-medium text-[#78827D] whitespace-nowrap",
                  col.align === "right" ? "text-right" : "text-left"
                )}
              >
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[#E7EBE8]">
          {rows.map((row) => (
            <tr
              key={rowKey(row)}
              onClick={onRowClick ? () => onRowClick(row) : undefined}
              className={cn(
                "transition-colors duration-150",
                onRowClick ? "cursor-pointer hover:bg-[#F7F8F7]" : "hover:bg-[#FAFBF9]"
              )}
            >
              {columns.map((col) => (
                <td
                  key={col.key}
                  className={cn(
                    "px-4 py-3 text-[#202824] align-middle",
                    col.align === "right" ? "text-right tabular-nums" : "text-left"
                  )}
                >
                  {col.render(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-[#D8DFDA] bg-white px-6 py-12 text-center">
      <p className="text-sm font-medium text-[#202824]">{title}</p>
      <p className="mt-1 max-w-sm text-xs text-[#78827D]">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function LoadingSkeleton({ rows = 4 }: { rows?: number }) {
  return (
    <div className="space-y-3 rounded-xl border border-[#E7EBE8] bg-white p-5" aria-busy="true">
      <div className="h-4 w-40 rounded bg-[#EDF3F0]" />
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="h-9 w-full rounded-lg bg-[#F7F8F7]" />
      ))}
    </div>
  );
}

export function ConfirmationPanel({
  title,
  summary,
  details,
  status,
  onApprove,
  onReject,
  approveLabel = "Approve & execute",
  rejectLabel = "Cancel",
}: {
  title: string;
  summary: string;
  details: { label: string; value: string }[];
  status: "pending" | "approved" | "rejected";
  onApprove: () => void;
  onReject: () => void;
  approveLabel?: string;
  rejectLabel?: string;
}) {
  return (
    <div className="mt-3 rounded-xl border border-[#D4E2DC] bg-[#F7FAF8] p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-[#327A68]" strokeWidth={1.5} />
          <span className="text-sm font-medium text-[#202824]">{title}</span>
        </div>
        <StatusBadge
          label={
            status === "approved"
              ? "Approved"
              : status === "rejected"
                ? "Cancelled"
                : "Approval required"
          }
          tone={
            status === "approved"
              ? "success"
              : status === "rejected"
                ? "neutral"
                : "warning"
          }
        />
      </div>
      <p className="mt-1 text-xs text-[#78827D]">{summary}</p>
      <dl className="mt-3 grid grid-cols-1 gap-2 rounded-lg border border-[#E7EBE8] bg-white p-3 sm:grid-cols-2">
        {details.map((item) => (
          <div key={item.label}>
            <dt className="text-[11px] text-[#78827D]">{item.label}</dt>
            <dd className="text-xs font-medium text-[#202824] tabular-nums">{item.value}</dd>
          </div>
        ))}
      </dl>
      {status === "pending" && (
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <Button size="sm" onClick={onApprove}>
            {approveLabel}
          </Button>
          <Button size="sm" variant="secondary" onClick={onReject}>
            {rejectLabel}
          </Button>
        </div>
      )}
    </div>
  );
}

export function DropdownSelect<T extends string>({
  value,
  onChange,
  options,
  label,
}: {
  value: T;
  onChange: (value: T) => void;
  options: { value: T; label: string }[];
  label: string;
}) {
  const current = options.find((o) => o.value === value)?.label ?? value;
  return (
    <DropdownMenuPrimitive.Root>
      <DropdownMenuPrimitive.Trigger asChild>
        <button
          type="button"
          aria-label={label}
          className="inline-flex h-9 items-center justify-between gap-2 rounded-lg border border-[#E7EBE8] bg-white px-3 text-sm text-[#202824] transition-colors hover:bg-[#F7F8F7] focus-visible:outline-2 focus-visible:outline-[#327A68]"
        >
          <span>{current}</span>
          <ChevronDown className="h-4 w-4 text-[#78827D]" strokeWidth={1.5} />
        </button>
      </DropdownMenuPrimitive.Trigger>
      <DropdownMenuPrimitive.Portal>
        <DropdownMenuPrimitive.Content
          align="end"
          sideOffset={4}
          className="z-50 min-w-[160px] rounded-xl border border-[#E7EBE8] bg-white p-1 shadow-[0_8px_24px_rgba(0,0,0,0.08)]"
        >
          {options.map((option) => (
            <DropdownMenuPrimitive.Item
              key={option.value}
              onSelect={() => onChange(option.value)}
              className="flex cursor-pointer items-center justify-between rounded-lg px-2.5 py-1.5 text-sm text-[#202824] outline-none hover:bg-[#EDF3F0] focus:bg-[#EDF3F0]"
            >
              <span>{option.label}</span>
              {option.value === value && (
                <Check className="h-3.5 w-3.5 text-[#327A68]" strokeWidth={1.5} />
              )}
            </DropdownMenuPrimitive.Item>
          ))}
        </DropdownMenuPrimitive.Content>
      </DropdownMenuPrimitive.Portal>
    </DropdownMenuPrimitive.Root>
  );
}
