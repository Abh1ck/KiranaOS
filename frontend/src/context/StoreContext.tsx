import * as React from "react";
import {
  INITIAL_ASSISTANT_MESSAGES,
  INITIAL_SETTINGS,
  SAMPLE_CALL_LOGS,
  SAMPLE_CUSTOMERS,
  SAMPLE_MOVEMENTS,
  SAMPLE_ORDERS,
  SAMPLE_PRODUCTS,
  SAMPLE_PURCHASE_ORDERS,
  SAMPLE_REMINDERS,
  SAMPLE_SUPPLIERS,
} from "@/data/mockData";
import type {
  AssistantMessage,
  CallLog,
  Customer,
  Order,
  Product,
  PurchaseOrder,
  ScheduledReminder,
  StockMovement,
  StoreSettings,
  Supplier,
} from "@/types";

interface StoreContextValue {
  settings: StoreSettings;
  updateSettings: (next: Partial<StoreSettings>) => void;
  products: Product[];
  addProduct: (p: Omit<Product, "id">) => void;
  updateProduct: (id: string, next: Partial<Product>) => void;
  deleteProduct: (id: string) => void;
  adjustStock: (productId: string, delta: number, note: string) => void;
  movements: StockMovement[];
  customers: Customer[];
  orders: Order[];
  createOrder: (order: Omit<Order, "id" | "orderNumber" | "invoiceNumber" | "createdAt">) => Order;
  suppliers: Supplier[];
  purchaseOrders: PurchaseOrder[];
  approvePurchaseOrder: (poId: string) => void;
  callLogs: CallLog[];
  addCallLog: (log: Omit<CallLog, "id">) => void;
  reminders: ScheduledReminder[];
  addReminder: (rem: Omit<ScheduledReminder, "id">) => void;
  messages: AssistantMessage[];
  setMessages: React.Dispatch<React.SetStateAction<AssistantMessage[]>>;
}

const StoreContext = React.createContext<StoreContextValue | null>(null);

export function StoreProvider({ children }: { children: React.ReactNode }) {
  const [settings, setSettings] = React.useState<StoreSettings>(INITIAL_SETTINGS);
  const [products, setProducts] = React.useState<Product[]>(SAMPLE_PRODUCTS);
  const [movements, setMovements] = React.useState<StockMovement[]>(SAMPLE_MOVEMENTS);
  const [customers, setCustomers] = React.useState<Customer[]>(SAMPLE_CUSTOMERS);
  const [orders, setOrders] = React.useState<Order[]>(SAMPLE_ORDERS);
  const [suppliers] = React.useState<Supplier[]>(SAMPLE_SUPPLIERS);
  const [purchaseOrders, setPurchaseOrders] = React.useState<PurchaseOrder[]>(
    SAMPLE_PURCHASE_ORDERS
  );
  const [callLogs, setCallLogs] = React.useState<CallLog[]>(SAMPLE_CALL_LOGS);
  const [reminders, setReminders] = React.useState<ScheduledReminder[]>(SAMPLE_REMINDERS);
  const [messages, setMessages] = React.useState<AssistantMessage[]>(INITIAL_ASSISTANT_MESSAGES);

  const updateSettings = (next: Partial<StoreSettings>) => {
    setSettings((prev) => ({ ...prev, ...next }));
  };

  const addProduct = (p: Omit<Product, "id">) => {
    const id = `prod-${Date.now()}`;
    setProducts((prev) => [{ ...p, id }, ...prev]);
  };

  const updateProduct = (id: string, next: Partial<Product>) => {
    setProducts((prev) => prev.map((p) => (p.id === id ? { ...p, ...next } : p)));
  };

  const deleteProduct = (id: string) => {
    setProducts((prev) => prev.filter((p) => p.id !== id));
  };

  const adjustStock = (productId: string, delta: number, note: string) => {
    setProducts((prev) =>
      prev.map((p) => {
        if (p.id !== productId) return p;
        const nextQty = Math.max(0, p.stockQuantity + delta);
        const mov: StockMovement = {
          id: `mov-${Date.now()}-${Math.random().toString(36).slice(2, 5)}`,
          productId: p.id,
          productName: p.name,
          movementType: delta < 0 ? "sale" : "adjustment",
          quantityDelta: delta,
          stockBefore: p.stockQuantity,
          stockAfter: nextQty,
          reference: "MANUAL-ADJ",
          note,
          createdAt: new Date().toISOString(),
        };
        setMovements((m) => [mov, ...m]);
        return { ...p, stockQuantity: nextQty };
      })
    );
  };

  const createOrder = (
    input: Omit<Order, "id" | "orderNumber" | "invoiceNumber" | "createdAt">
  ): Order => {
    const seq = 105 + orders.length;
    const newOrder: Order = {
      ...input,
      id: `ord-${Date.now()}`,
      orderNumber: `ORD-20261210-0${seq}`,
      invoiceNumber: `INV-2026-0${310 + seq}`,
      createdAt: new Date().toISOString(),
    };
    setOrders((prev) => [newOrder, ...prev]);

    // Deduct stock on confirmed order
    setProducts((prev) =>
      prev.map((prod) => {
        const line = input.items.find((i) => i.productId === prod.id);
        if (!line) return prod;
        const nextQty = Math.max(0, prod.stockQuantity - line.quantity);
        setMovements((m) => [
          {
            id: `mov-${Date.now()}-${prod.id}`,
            productId: prod.id,
            productName: prod.name,
            movementType: "sale",
            quantityDelta: -line.quantity,
            stockBefore: prod.stockQuantity,
            stockAfter: nextQty,
            reference: newOrder.orderNumber,
            note: `Order ${newOrder.orderNumber}`,
            createdAt: newOrder.createdAt,
          },
          ...m,
        ]);
        return { ...prod, stockQuantity: nextQty };
      })
    );

    if (input.customerId) {
      setCustomers((prev) =>
        prev.map((c) =>
          c.id === input.customerId
            ? {
                ...c,
                totalSpent: c.totalSpent + input.totalAmount,
                orderCount: c.orderCount + 1,
                lastOrderAt: newOrder.createdAt,
                outstandingBalance:
                  input.paymentMethod === "credit"
                    ? c.outstandingBalance + input.totalAmount
                    : c.outstandingBalance,
              }
            : c
        )
      );
    }

    return newOrder;
  };

  const approvePurchaseOrder = (poId: string) => {
    setPurchaseOrders((prev) =>
      prev.map((po) => (po.id === poId ? { ...po, status: "sent" } : po))
    );
  };

  const addCallLog = (log: Omit<CallLog, "id">) => {
    setCallLogs((prev) => [{ ...log, id: `call-${Date.now()}` }, ...prev]);
  };

  const addReminder = (rem: Omit<ScheduledReminder, "id">) => {
    setReminders((prev) => [{ ...rem, id: `rem-${Date.now()}` }, ...prev]);
  };

  return (
    <StoreContext.Provider
      value={{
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
        suppliers,
        purchaseOrders,
        approvePurchaseOrder,
        callLogs,
        addCallLog,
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
