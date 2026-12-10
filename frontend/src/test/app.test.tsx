import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import App from "@/App";
import { formatINR } from "@/lib/format";

function makeFetchMock(failDashboard = false) {
  return vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    const okJson = (data: unknown, status = 200) =>
      new Response(JSON.stringify(data), {
        status,
        headers: { "Content-Type": "application/json" },
      });

    if (url.includes("/api/v1/dashboard")) {
      if (failDashboard) {
        return okJson({ detail: "Backend unavailable" }, 503);
      }
      return okJson({
        period: "weekly",
        kpis: {
          revenue: 74290,
          prev_revenue: 65100,
          revenue_delta_pct: 14.1,
          orders_count: 144,
          orders_delta: 12,
          gross_profit_estimate: 12630,
          margin_pct: 17.0,
          outstanding_payments: 1345,
          pending_customers_count: 3,
        },
        sales_series: [{ label: "10 Dec", revenue: 11420, orders: 12 }],
        low_stock_products: [
          {
            id: "prod-2",
            name: "Amul Taaza Toned Milk 1L",
            unit: "litre",
            stock_quantity: 6,
            min_stock_level: 15,
          },
        ],
        top_products: [{ name: "Maggi 2-Minute Noodles 70g", units: 42, revenue: 588 }],
        recent_orders: [],
        recommendations: [],
      });
    }
    if (url.includes("/api/v1/products") && (!init?.method || init.method === "GET")) {
      return okJson([
        {
          id: "prod-1",
          sku: "KIR-MAG-70",
          name: "Maggi 2-Minute Noodles 70g",
          category: "Instant Food",
          unit: "pcs",
          purchase_price: 11.5,
          selling_price: 14,
          tax_rate: 12,
          stock_quantity: 48,
          min_stock_level: 20,
          expiry_date: null,
          supplier_id: "sup-2",
          supplier_name: "Metro FMCG Wholesale",
          aliases: ["maggi"],
        },
      ]);
    }
    if (url.includes("/api/v1/inventory/movements")) return okJson([]);
    if (url.includes("/api/v1/customers")) {
      if (url.endsWith("/customers")) {
        return okJson([
          {
            id: "cust-1",
            name: "Rahul Verma",
            phone: "+91 98112 45012",
            email: "rahul@example.in",
            preferred_language: "hinglish",
            communication_consent: true,
            call_consent: true,
            email_consent: true,
            credit_limit: 2500,
            outstanding_balance: 450,
            total_spent: 12480,
            order_count: 19,
          },
        ]);
      }
      return okJson({
        id: "cust-1",
        name: "Rahul Verma",
        phone: "+91 98112 45012",
        preferred_language: "hinglish",
        communication_consent: true,
        call_consent: true,
        email_consent: true,
        credit_limit: 2500,
        outstanding_balance: 450,
        total_spent: 12480,
        order_count: 19,
        favourite_products: [],
        preferences: [],
        memories: [],
        recent_orders: [],
        payments: [],
        communications: [],
        call_logs: [],
      });
    }
    if (url.includes("/api/v1/orders") && init?.method === "POST") {
      return okJson(
        {
          id: "ord-new",
          order_number: "ORD-20261210-0145",
          customer_id: null,
          customer_name: "Walk-in Customer",
          status: "completed",
          payment_status: "paid",
          payment_method: "upi",
          source: "pos",
          subtotal: 14,
          discount_amount: 0,
          tax_amount: 1.68,
          total_amount: 15.68,
          invoice_id: "inv-new",
          invoice_number: "INV-2026-0145",
          created_at: new Date().toISOString(),
          items: [],
        },
        201
      );
    }
    if (url.includes("/api/v1/orders")) return okJson([]);
    if (url.includes("/api/v1/suppliers/reorder-suggestions")) return okJson([]);
    if (url.includes("/api/v1/suppliers")) return okJson([]);
    if (url.includes("/api/v1/purchase-orders")) return okJson([]);
    if (url.includes("/api/v1/calls")) return okJson([]);
    if (url.includes("/api/v1/reminders")) return okJson([]);
    if (url.includes("/api/v1/analytics/growth")) {
      return okJson({
        weekly_revenue: 74290,
        weekly_growth_pct: 14.1,
        monthly_revenue: 278790,
        monthly_growth_pct: 11.4,
        monthly_profit_estimate: 47390,
        repeat_customer_rate: 68,
        active_repeat_buyers: 4,
        inventory_cost_valuation: 18500,
        inventory_retail_valuation: 22400,
        weekly_comparison: [{ day: "Thu", current: 9640, previous: 8500 }],
        forecasts: [
          {
            product_id: "prod-1",
            product_name: "Maggi 2-Minute Noodles 70g",
            unit: "pcs",
            current_stock: 48,
            sold_last_30d: 90,
            estimated_7d_demand: 21,
            estimated_30d_demand: 90,
            is_estimate: true,
            note: "Steady daily movement",
          },
        ],
        has_sufficient_history: true,
      });
    }
    if (url.includes("/api/v1/settings")) {
      return okJson({
        store_id: "store-sharma-01",
        store_name: "Sharma General Store",
        owner_name: "Rajesh Sharma",
        phone: "+91 98204 11290",
        currency: "INR",
        preferred_language: "hinglish",
        ollama_model: "qwen3.5:4b",
        email_provider: "mock",
        telephony_provider: "simulated",
        low_stock_alerts: true,
        daily_summary_email: true,
        auto_backup: true,
      });
    }
    return okJson({});
  });
}

describe("KiranaOS Phase 2 Frontend API Integration", () => {
  beforeEach(() => {
    window.history.pushState({}, "", "/");
    vi.restoreAllMocks();
  });

  it("formats INR cleanly", () => {
    expect(formatINR(450)).toBe("₹450");
    expect(formatINR(12480)).toBe("₹12,480");
    expect(formatINR(54.5, true)).toBe("₹54.5");
  });

  it("loads live dashboard from FastAPI and navigates modules", async () => {
    globalThis.fetch = makeFetchMock() as any;
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Store overview")).toBeInTheDocument();
      expect(screen.getByText("₹74,290")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("link", { name: "Inventory" }));
    await waitFor(() => {
      expect(screen.getByText("Maggi 2-Minute Noodles 70g")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("link", { name: "Growth Insights" }));
    await waitFor(() => {
      expect(screen.getByText("Estimate (not guaranteed)")).toBeInTheDocument();
    });
  });

  it("shows error state when dashboard endpoint fails", async () => {
    globalThis.fetch = makeFetchMock(true) as any;
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Unable to load store overview")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Retry" })).toBeInTheDocument();
    });
  });

  it("submits POS sale via POST /api/v1/orders", async () => {
    globalThis.fetch = makeFetchMock() as any;
    window.history.pushState({}, "", "/pos");
    render(<App />);

    const maggiBtn = await screen.findByRole("button", { name: /Maggi 2-Minute Noodles 70g/i });
    fireEvent.click(maggiBtn);

    const confirmBtn = screen.getByRole("button", { name: /Confirm sale/i });
    expect(confirmBtn).toHaveTextContent("₹15.68");
    fireEvent.click(confirmBtn);

    await waitFor(() => {
      expect(screen.getByText("INV-2026-0145")).toBeInTheDocument();
    });
  });
});
