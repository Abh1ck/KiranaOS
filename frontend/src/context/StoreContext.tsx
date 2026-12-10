import * as React from "react";
import { api } from "@/lib/api";
import type {
  AssistantMessage,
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

const DEFAULT_SETTINGS: StoreSettings = {
  storeName: "Sharma General Store",
  ownerName: "Rajesh Sharma",
  phone: "+91 98204 11290",
  email: "",
  address: "",
  gstin: "",
  currency: "INR",
  preferredLanguage: "hinglish",
  ollamaModel: "qwen3.5:4b",
  emailProvider: "mock",
  telephonyProvider: "simulated",
  lowStockAlerts: true,
  dailySummaryEmail: true,
  autoBackup: true,
};

const INITIAL_ASSISTANT_MESSAGES: AssistantMessage[] = [
  {
    id: "msg-init-1",
    role: "user",
    content: "Bhaiya, Rahul ko 2 Maggi aur ek litre doodh de do.",
    language: "hinglish",
    timestamp: new Date().toISOString(),
  },
  {
    id: "msg-init-2",
    role: "assistant",
    content:
      "Rahul Verma ke order ke liye 2 Maggi 70g aur 1 litre Amul Taaza Milk check kar liya hai. Confirm kar doon? (Full Ollama + 6 MCP servers orchestrator connects in Phases 3–4.)",
    language: "hinglish",
    timestamp: new Date().toISOString(),
    confirmation: {
      id: "conf-init-1",
      actionType: "confirm_order",
      title: "Confirm customer order",
      summary: "Stock will be deducted and an invoice created in SQLite upon approval.",
      details: [
        { label: "Customer", value: "Rahul Verma" },
        { label: "Items", value: "2x Maggi 70g, 1x Amul Taaza Milk 1L" },
        { label: "Verified Total", value: "Calculated by backend on confirm" },
      ],
      status: "pending",
    },
  },
];

interface StoreContextValue {
  loading: boolean;
  error: string | null;
  backendConnected: boolean;
  refreshAll: () => Promise<void>;
  settings: StoreSettings;
  updateSettings: (next: Partial<StoreSettings>) => Promise<void>;
  products: Product[];
  addProduct: (p: {
    name: string;
    sku: string;
    category: string;
    unit: string;
    purchasePrice: number;
    sellingPrice: number;
    taxRate: number;
    stockQuantity: number;
    minStockLevel: number;
    expiryDate: string | null;
    supplierId: string;
  }) => Promise<void>;
  updateProduct: (id: string, next: Partial<Product>) => Promise<void>;
  deleteProduct: (id: string) => Promise<void>;
  adjustStock: (productId: string, delta: number, note: string) => Promise<void>;
  movements: StockMovement[];
  customers: Customer[];
  orders: Order[];
  createOrder: (input: {
    customerId: string | null;
    items: { productId: string; quantity: number }[];
    discountAmount: number;
    paymentMethod: PaymentMethod;
    source: "pos" | "ai_assistant" | "voice";
  }) => Promise<Order>;
  recordPayment: (orderId: string, amount: number, method: PaymentMethod) => Promise<void>;
  suppliers: Supplier[];
  purchaseOrders: PurchaseOrder[];
  approvePurchaseOrder: (poId: string) => Promise<void>;
  callLogs: CallLog[];
  initiateCall: (payload: {
    customerId: string;
    language: LanguageCode;
    script?: string;
  }) => Promise<CallLog>;
  reminders: ScheduledReminder[];
  addReminder: (rem: {
    customerId: string;
    channel: "call" | "email";
    scheduledFor: string;
    message?: string;
  }) => Promise<void>;
  messages: AssistantMessage[];
  setMessages: React.Dispatch<React.SetStateAction<AssistantMessage[]>>;
}

const StoreContext = React.createContext<StoreContextValue | null>(null);

export function StoreProvider({ children }: { children: React.ReactNode }) {
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const [backendConnected, setBackendConnected] = React.useState(false);

  const [settings, setSettings] = React.useState<StoreSettings>(DEFAULT_SETTINGS);
  const [products, setProducts] = React.useState<Product[]>([]);
  const [movements, setMovements] = React.useState<StockMovement[]>([]);
  const [customers, setCustomers] = React.useState<Customer[]>([]);
  const [orders, setOrders] = React.useState<Order[]>([]);
  const [suppliers, setSuppliers] = React.useState<Supplier[]>([]);
  const [purchaseOrders, setPurchaseOrders] = React.useState<PurchaseOrder[]>([]);
  const [callLogs, setCallLogs] = React.useState<CallLog[]>([]);
  const [reminders, setReminders] = React.useState<ScheduledReminder[]>([]);
  const [messages, setMessages] = React.useState<AssistantMessage[]>(INITIAL_ASSISTANT_MESSAGES);

  const refreshAll = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [prods, movs, custs, ords, sups, pos, calls, rems, sets] = await Promise.all([
        api.listProducts(),
        api.listMovements(),
        api.listCustomers(),
        api.listOrders(),
        api.listSuppliers(),
        api.listPurchaseOrders(),
        api.listCalls(),
        api.listReminders(),
        api.getSettings(),
      ]);
      setProducts(prods);
      setMovements(movs);
      setCustomers(custs);
      setOrders(ords);
      setSuppliers(sups);
      setPurchaseOrders(pos);
      setCallLogs(calls);
      setReminders(rems);
      setSettings(sets);
      setBackendConnected(true);
    } catch (err) {
      setBackendConnected(false);
      setError(err instanceof Error ? err.message : "Unable to connect to KiranaOS backend API");
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  const updateSettings = async (next: Partial<StoreSettings>) => {
    const updated = await api.updateSettings(next);
    setSettings(updated);
  };

  const addProduct: StoreContextValue["addProduct"] = async (p) => {
    await api.createProduct({
      name: p.name,
      sku: p.sku,
      category_name: p.category,
      unit: p.unit,
      purchase_price: p.purchasePrice,
      selling_price: p.sellingPrice,
      tax_rate: p.taxRate,
      stock_quantity: p.stockQuantity,
      min_stock_level: p.minStockLevel,
      expiry_date: p.expiryDate,
      preferred_supplier_id: p.supplierId || null,
    });
    const [prods, movs] = await Promise.all([api.listProducts(), api.listMovements()]);
    setProducts(prods);
    setMovements(movs);
  };

  const updateProduct = async (id: string, next: Partial<Product>) => {
    await api.updateProduct(id, {
      name: next.name,
      sku: next.sku,
      category_name: next.category,
      unit: next.unit,
      purchase_price: next.purchasePrice,
      selling_price: next.sellingPrice,
      tax_rate: next.taxRate,
      stock_quantity: next.stockQuantity,
      min_stock_level: next.minStockLevel,
      expiry_date: next.expiryDate,
      preferred_supplier_id: next.supplierId,
    });
    const [prods, movs] = await Promise.all([api.listProducts(), api.listMovements()]);
    setProducts(prods);
    setMovements(movs);
  };

  const deleteProduct = async (id: string) => {
    await api.deleteProduct(id);
    setProducts((prev) => prev.filter((p) => p.id !== id));
  };

  const adjustStock = async (productId: string, delta: number, note: string) => {
    await api.adjustStock(productId, delta, note);
    const [prods, movs] = await Promise.all([api.listProducts(), api.listMovements()]);
    setProducts(prods);
    setMovements(movs);
  };

  const createOrder: StoreContextValue["createOrder"] = async (input) => {
    const created = await api.createOrder({
      customer_id: input.customerId,
      items: input.items.map((i) => ({ product_id: i.productId, quantity: i.quantity })),
      discount_amount: input.discountAmount,
      payment_method: input.paymentMethod,
      source: input.source,
      confirm_immediately: true,
    });
    const [ords, prods, movs, custs] = await Promise.all([
      api.listOrders(),
      api.listProducts(),
      api.listMovements(),
      api.listCustomers(),
    ]);
    setOrders(ords);
    setProducts(prods);
    setMovements(movs);
    setCustomers(custs);
    return created;
  };

  const recordPayment = async (orderId: string, amount: number, method: PaymentMethod) => {
    await api.recordPayment(orderId, amount, method);
    const [ords, custs] = await Promise.all([api.listOrders(), api.listCustomers()]);
    setOrders(ords);
    setCustomers(custs);
  };

  const approvePurchaseOrder = async (poId: string) => {
    const updated = await api.updatePurchaseOrderStatus(poId, "sent");
    setPurchaseOrders((prev) => prev.map((po) => (po.id === poId ? updated : po)));
  };

  const initiateCall: StoreContextValue["initiateCall"] = async (payload) => {
    const created = await api.initiateCall({
      customer_id: payload.customerId,
      language: payload.language,
      script: payload.script,
      approved: true,
    });
    setCallLogs((prev) => [created, ...prev]);
    return created;
  };

  const addReminder: StoreContextValue["addReminder"] = async (rem) => {
    const created = await api.createReminder({
      customer_id: rem.customerId,
      channel: rem.channel,
      scheduled_for: new Date(rem.scheduledFor).toISOString(),
      message: rem.message,
    });
    setReminders((prev) => [...prev, created]);
  };

  return (
    <StoreContext.Provider
      value={{
        loading,
        error,
        backendConnected,
        refreshAll,
        settings,
        updateSettings,
        products,
        addProduct,
        updateProduct,
        deleteProduct,
        adjustStock,
        movements,
        customers,
        orders,
        createOrder,
        recordPayment,
        suppliers,
        purchaseOrders,
        approvePurchaseOrder,
        callLogs,
        initiateCall,
        reminders,
        addReminder,
        messages,
        setMessages,
      }}
    >
      {children}
    </StoreContext.Provider>
  );
}

export function useStore() {
  const ctx = React.useContext(StoreContext);
  if (!ctx) throw new Error("useStore must be used inside StoreProvider");
  return ctx;
}
