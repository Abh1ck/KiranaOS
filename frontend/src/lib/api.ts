import type {
  CallLog,
  Customer,
  LanguageCode,
  Order,
  PaymentMethod,
  Product,
  PurchaseOrder,
  ScheduledReminder,
  StockMovement,
  StoreSettings,
  Supplier,
} from "@/types";

const BASE = "/api/v1";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) message = String(body.detail);
    } catch {
      // ignore non-json error body
    }
    throw new ApiError(message, res.status);
  }
  return res.json() as Promise<T>;
}

// --- Mappers from snake_case FastAPI payloads to Frontend types ---
function mapProduct(raw: any): Product {
  return {
    id: raw.id,
    sku: raw.sku,
    name: raw.name,
    category: raw.category,
    unit: raw.unit,
    purchasePrice: Number(raw.purchase_price),
    sellingPrice: Number(raw.selling_price),
    taxRate: Number(raw.tax_rate),
    stockQuantity: Number(raw.stock_quantity),
    minStockLevel: Number(raw.min_stock_level),
    expiryDate: raw.expiry_date ?? null,
    supplierId: raw.supplier_id ?? "",
    supplierName: raw.supplier_name ?? "Unassigned",
    aliases: raw.aliases ?? [],
  };
}

function mapMovement(raw: any): StockMovement {
  return {
    id: raw.id,
    productId: raw.product_id,
    productName: raw.product_name,
    movementType: raw.movement_type,
    quantityDelta: Number(raw.quantity_delta),
    stockBefore: Number(raw.stock_before),
    stockAfter: Number(raw.stock_after),
    reference: raw.reference,
    note: raw.note,
    createdAt: raw.created_at,
  };
}

function mapCustomerSummary(raw: any): Customer {
  return {
    id: raw.id,
    name: raw.name,
    phone: raw.phone,
    email: raw.email ?? null,
    address: raw.address ?? "",
    preferredLanguage: (raw.preferred_language ?? "hinglish") as LanguageCode,
    communicationConsent: Boolean(raw.communication_consent),
    callConsent: Boolean(raw.call_consent),
    emailConsent: Boolean(raw.email_consent),
    creditLimit: Number(raw.credit_limit ?? 0),
    outstandingBalance: Number(raw.outstanding_balance ?? 0),
    totalSpent: Number(raw.total_spent ?? 0),
    orderCount: Number(raw.order_count ?? 0),
    lastOrderAt: raw.last_order_at ?? "",
    favouriteProducts: (raw.favourite_products ?? []).map((f: any) => ({
      name: f.name,
      count: Number(f.count),
    })),
    preferences: raw.preferences ?? [],
    memories: (raw.memories ?? []).map((m: any) => ({
      id: m.id,
      content: m.content,
      source: m.source,
      createdAt: m.created_at,
    })),
  };
}

function mapOrder(raw: any): Order {
  return {
    id: raw.id,
    orderNumber: raw.order_number,
    customerId: raw.customer_id ?? null,
    customerName: raw.customer_name ?? "Walk-in Customer",
    status: raw.status,
    paymentStatus: raw.payment_status,
    paymentMethod: (raw.payment_method ?? "upi") as PaymentMethod,
    source: raw.source,
    subtotal: Number(raw.subtotal),
    discountAmount: Number(raw.discount_amount),
    taxAmount: Number(raw.tax_amount),
    totalAmount: Number(raw.total_amount),
    invoiceId: raw.invoice_id ?? null,
    invoiceNumber: raw.invoice_number ?? null,
    createdAt: raw.created_at,
    items: (raw.items ?? []).map((it: any) => ({
      productId: it.product_id,
      productName: it.product_name,
      quantity: Number(it.quantity),
      unit: it.unit,
      unitPrice: Number(it.unit_price),
      taxRate: Number(it.tax_rate),
      lineTotal: Number(it.line_total),
    })),
  };
}

function mapSupplier(raw: any): Supplier {
  return {
    id: raw.id,
    name: raw.name,
    contactPerson: raw.contact_person ?? "",
    phone: raw.phone,
    email: raw.email ?? "",
    leadTimeDays: Number(raw.lead_time_days ?? 2),
    suppliedProductIds: [],
    pendingOrdersCount: Number(raw.pending_orders_count ?? 0),
    lastOrderDate: raw.last_order_date ?? "",
  };
}

function mapPO(raw: any): PurchaseOrder {
  return {
    id: raw.id,
    poNumber: raw.po_number,
    supplierId: raw.supplier_id,
    supplierName: raw.supplier_name,
    status: raw.status,
    totalAmount: Number(raw.total_amount),
    draftMessage: raw.draft_message ?? "",
    createdAt: raw.created_at,
    items: (raw.items ?? []).map((it: any) => ({
      productId: it.product_id,
      productName: it.product_name,
      quantity: Number(it.quantity),
      unitCost: Number(it.unit_cost),
    })),
  };
}

function mapCall(raw: any): CallLog {
  return {
    id: raw.id,
    customerId: raw.customer_id,
    customerName: raw.customer_name,
    phoneNumber: raw.phone_number,
    language: (raw.language ?? "hi") as LanguageCode,
    durationSeconds: Number(raw.duration_seconds ?? 0),
    outcome: raw.outcome,
    isSimulated: Boolean(raw.is_simulated),
    consentVerified: Boolean(raw.consent_verified),
    script: raw.script,
    transcript: raw.transcript ?? "",
    startedAt: raw.started_at,
  };
}

function mapReminder(raw: any): ScheduledReminder {
  return {
    id: raw.id,
    customerId: raw.customer_id,
    customerName: raw.customer_name,
    amount: Number(raw.amount ?? 0),
    channel: raw.channel,
    scheduledFor: raw.scheduled_for,
    status: raw.status,
  };
}

function mapSettings(raw: any): StoreSettings {
  return {
    storeName: raw.store_name,
    ownerName: raw.owner_name,
    phone: raw.phone,
    email: raw.email ?? "",
    address: raw.address ?? "",
    gstin: raw.gstin ?? "",
    currency: "INR",
    preferredLanguage: (raw.preferred_language ?? "hinglish") as LanguageCode,
    ollamaModel: raw.ollama_model ?? "qwen3.5:4b",
    emailProvider: raw.email_provider ?? "mock",
    telephonyProvider: raw.telephony_provider ?? "simulated",
    lowStockAlerts: Boolean(raw.low_stock_alerts),
    dailySummaryEmail: Boolean(raw.daily_summary_email),
    autoBackup: Boolean(raw.auto_backup),
  };
}

export interface DashboardPayload {
  period: "daily" | "weekly" | "monthly";
  kpis: {
    revenue: number;
    prev_revenue: number;
    revenue_delta_pct: number;
    orders_count: number;
    orders_delta: number;
    gross_profit_estimate: number;
    margin_pct: number;
    outstanding_payments: number;
    pending_customers_count: number;
  };
  sales_series: { label: string; revenue: number; orders: number }[];
  low_stock_products: {
    id: string;
    name: string;
    unit: string;
    stock_quantity: number;
    min_stock_level: number;
  }[];
  top_products: { name: string; units: number; revenue: number }[];
  recent_orders: {
    id: string;
    order_number: string;
    customer_name: string;
    total_amount: number;
    payment_status: string;
    created_at: string;
  }[];
  recommendations: { title: string; detail: string; action_label: string; to: string }[];
}

export interface GrowthPayload {
  weekly_revenue: number;
  weekly_growth_pct: number;
  monthly_revenue: number;
  monthly_growth_pct: number;
  monthly_profit_estimate: number;
  repeat_customer_rate: number;
  active_repeat_buyers: number;
  inventory_cost_valuation: number;
  inventory_retail_valuation: number;
  weekly_comparison: { day: string; current: number; previous: number }[];
  forecasts: {
    product_id: string;
    product_name: string;
    unit: string;
    current_stock: number;
    sold_last_30d: number;
    estimated_7d_demand: number;
    estimated_30d_demand: number;
    is_estimate: boolean;
    note: string;
  }[];
  has_sufficient_history: boolean;
}

export interface CustomerDetailPayload extends Customer {
  recentOrders: {
    id: string;
    orderNumber: string;
    totalAmount: number;
    paymentStatus: string;
    status: string;
    invoiceNumber: string | null;
    createdAt: string;
  }[];
  payments: { id: string; amount: number; method: string; status: string; paidAt: string | null }[];
  communications: {
    id: string;
    channel: string;
    subject: string | null;
    status: string;
    provider: string;
    createdAt: string;
  }[];
  callLogs: {
    id: string;
    language: string;
    durationSeconds: number;
    outcome: string;
    isSimulated: boolean;
    script: string;
    transcript: string | null;
    startedAt: string | null;
  }[];
}

export const api = {
  getHealth: () => request<{ status: string; database: { ok: boolean } }>("/health"),
  getMcpStatus: () =>
    request<{ phase: number; servers: { name: string; tools: number; transport: string; status: string }[] }>("/mcp/status"),

  getDashboard: (period: "daily" | "weekly" | "monthly") =>
    request<DashboardPayload>(`/dashboard?period=${period}`),
  getGrowth: () => request<GrowthPayload>("/analytics/growth"),
  getReportSummary: (reportType: string) =>
    request<any>(`/reports/summary?report_type=${encodeURIComponent(reportType)}`),

  listProducts: async () => (await request<any[]>("/products")).map(mapProduct),
  createProduct: async (payload: {
    name: string;
    sku: string;
    category_name: string;
    unit: string;
    purchase_price: number;
    selling_price: number;
    tax_rate: number;
    stock_quantity: number;
    min_stock_level: number;
    expiry_date: string | null;
    preferred_supplier_id: string | null;
  }) => mapProduct(await request<any>("/products", { method: "POST", body: JSON.stringify(payload) })),
  updateProduct: async (id: string, payload: Record<string, unknown>) =>
    mapProduct(await request<any>(`/products/${id}`, { method: "PATCH", body: JSON.stringify(payload) })),
  deleteProduct: (id: string) =>
    request<{ deleted: boolean }>(`/products/${id}`, { method: "DELETE" }),
  adjustStock: async (id: string, delta: number, note: string) =>
    mapProduct(
      await request<any>(`/products/${id}/stock`, {
        method: "POST",
        body: JSON.stringify({ quantity_delta: delta, movement_type: "adjustment", note }),
      })
    ),
  listMovements: async () => (await request<any[]>("/inventory/movements")).map(mapMovement),

  listCustomers: async () => (await request<any[]>("/customers")).map(mapCustomerSummary),
  getCustomerDetail: async (id: string): Promise<CustomerDetailPayload> => {
    const raw = await request<any>(`/customers/${id}`);
    return {
      ...mapCustomerSummary(raw),
      recentOrders: (raw.recent_orders ?? []).map((o: any) => ({
        id: o.id,
        orderNumber: o.order_number,
        totalAmount: Number(o.total_amount),
        paymentStatus: o.payment_status,
        status: o.status,
        invoiceNumber: o.invoice_number ?? null,
        createdAt: o.created_at,
      })),
      payments: (raw.payments ?? []).map((p: any) => ({
        id: p.id,
        amount: Number(p.amount),
        method: p.method,
        status: p.status,
        paidAt: p.paid_at,
      })),
      communications: (raw.communications ?? []).map((c: any) => ({
        id: c.id,
        channel: c.channel,
        subject: c.subject,
        status: c.status,
        provider: c.provider,
        createdAt: c.created_at,
      })),
      callLogs: (raw.call_logs ?? []).map((cl: any) => ({
        id: cl.id,
        language: cl.language,
        durationSeconds: Number(cl.duration_seconds),
        outcome: cl.outcome,
        isSimulated: Boolean(cl.is_simulated),
        script: cl.script,
        transcript: cl.transcript,
        startedAt: cl.started_at,
      })),
    };
  },
  createCustomer: async (payload: { name: string; phone: string; email?: string; preferred_language?: string }) =>
    mapCustomerSummary(await request<any>("/customers", { method: "POST", body: JSON.stringify(payload) })),

  listOrders: async () => (await request<any[]>("/orders")).map(mapOrder),
  calculateBill: (items: { product_id: string; quantity: number }[], discount_amount = 0) =>
    request<{
      items: any[];
      subtotal: number;
      discount_amount: number;
      tax_amount: number;
      total_amount: number;
      all_in_stock: boolean;
    }>("/orders/calculate", {
      method: "POST",
      body: JSON.stringify({ items, discount_amount }),
    }),
  createOrder: async (payload: {
    customer_id: string | null;
    items: { product_id: string; quantity: number }[];
    discount_amount: number;
    payment_method: PaymentMethod;
    source: "pos" | "ai_assistant" | "voice";
    confirm_immediately?: boolean;
    idempotency_key?: string;
  }) => mapOrder(await request<any>("/orders", { method: "POST", body: JSON.stringify(payload) })),
  recordPayment: (orderId: string, amount: number, method: PaymentMethod) =>
    request<any>(`/orders/${orderId}/payments`, {
      method: "POST",
      body: JSON.stringify({ amount, method, is_simulated: true }),
    }),

  listSuppliers: async () => (await request<any[]>("/suppliers")).map(mapSupplier),
  getReorderSuggestions: () => request<any[]>("/suppliers/reorder-suggestions"),
  listPurchaseOrders: async () => (await request<any[]>("/purchase-orders")).map(mapPO),
  updatePurchaseOrderStatus: async (poId: string, status: string) =>
    mapPO(
      await request<any>(`/purchase-orders/${poId}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      })
    ),

  listCalls: async () => (await request<any[]>("/calls")).map(mapCall),
  initiateCall: async (payload: { customer_id: string; language: LanguageCode; script?: string; approved: boolean }) =>
    mapCall(await request<any>("/calls/initiate", { method: "POST", body: JSON.stringify(payload) })),
  listReminders: async () => (await request<any[]>("/reminders")).map(mapReminder),
  createReminder: async (payload: { customer_id: string; channel: "call" | "email"; scheduled_for: string; message?: string }) =>
    mapReminder(await request<any>("/reminders", { method: "POST", body: JSON.stringify(payload) })),

  getSettings: async () => mapSettings(await request<any>("/settings")),
  updateSettings: async (payload: Partial<StoreSettings>) =>
    mapSettings(
      await request<any>("/settings", {
        method: "PATCH",
        body: JSON.stringify({
          store_name: payload.storeName,
          owner_name: payload.ownerName,
          phone: payload.phone,
          email: payload.email,
          address: payload.address,
          gstin: payload.gstin,
          preferred_language: payload.preferredLanguage,
          ollama_model: payload.ollamaModel,
          email_provider: payload.emailProvider,
          telephony_provider: payload.telephonyProvider,
          low_stock_alerts: payload.lowStockAlerts,
          daily_summary_email: payload.dailySummaryEmail,
          auto_backup: payload.autoBackup,
        }),
      })
    ),
  createBackup: () => request<{ backed_up: boolean; backup_file?: string }>("/settings/backup", { method: "POST" }),
};
