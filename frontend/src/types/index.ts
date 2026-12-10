export type LanguageCode = "en" | "hi" | "hinglish" | "kn";

export type OrderStatus = "draft" | "confirmed" | "packed" | "completed" | "cancelled";
export type PaymentStatus = "paid" | "pending" | "unpaid" | "partial";
export type PaymentMethod = "cash" | "upi" | "credit";

export interface Product {
  id: string;
  sku: string;
  name: string;
  category: string;
  unit: string;
  purchasePrice: number;
  sellingPrice: number;
  taxRate: number;
  stockQuantity: number;
  minStockLevel: number;
  expiryDate: string | null;
  supplierId: string;
  supplierName: string;
  aliases: string[];
}

export interface StockMovement {
  id: string;
  productId: string;
  productName: string;
  movementType: "sale" | "purchase" | "adjustment" | "return";
  quantityDelta: number;
  stockBefore: number;
  stockAfter: number;
  reference: string;
  note: string;
  createdAt: string;
}

export interface CustomerPreference {
  key: string;
  value: string;
}

export interface Customer {
  id: string;
  name: string;
  phone: string;
  email: string | null;
  address: string;
  preferredLanguage: LanguageCode;
  communicationConsent: boolean;
  callConsent: boolean;
  emailConsent: boolean;
  creditLimit: number;
  outstandingBalance: number;
  totalSpent: number;
  orderCount: number;
  lastOrderAt: string;
  favouriteProducts: { name: string; count: number }[];
  preferences: CustomerPreference[];
  memories: { id: string; content: string; source: string; createdAt: string }[];
}

export interface OrderItem {
  productId: string;
  productName: string;
  quantity: number;
  unit: string;
  unitPrice: number;
  taxRate: number;
  lineTotal: number;
}

export interface Order {
  id: string;
  orderNumber: string;
  customerId: string | null;
  customerName: string;
  status: OrderStatus;
  paymentStatus: PaymentStatus;
  paymentMethod: PaymentMethod;
  source: "pos" | "ai_assistant" | "voice";
  subtotal: number;
  discountAmount: number;
  taxAmount: number;
  totalAmount: number;
  invoiceId?: string | null;
  invoiceNumber: string | null;
  createdAt: string;
  items: OrderItem[];
}

export interface Supplier {
  id: string;
  name: string;
  contactPerson: string;
  phone: string;
  email: string;
  leadTimeDays: number;
  suppliedProductIds: string[];
  pendingOrdersCount: number;
  lastOrderDate: string;
}

export interface PurchaseOrder {
  id: string;
  poNumber: string;
  supplierId: string;
  supplierName: string;
  status: "draft" | "approved" | "sent" | "received";
  totalAmount: number;
  draftMessage: string;
  createdAt: string;
  items: { productId: string; productName: string; quantity: number; unitCost: number }[];
}

export interface CallLog {
  id: string;
  customerId: string;
  customerName: string;
  phoneNumber: string;
  language: LanguageCode;
  durationSeconds: number;
  outcome: "promised_payment" | "answered" | "no_answer" | "simulated";
  isSimulated: boolean;
  consentVerified: boolean;
  script: string;
  transcript: string;
  startedAt: string;
}

export interface ScheduledReminder {
  id: string;
  customerId: string;
  customerName: string;
  amount: number;
  channel: "call" | "email";
  scheduledFor: string;
  status: "scheduled" | "sent" | "cancelled";
}

export interface ToolTrace {
  server: string;
  tool: string;
  status: "completed" | "awaiting_approval" | "error";
  summary: string;
  durationMs: number;
}

export interface PendingConfirmation {
  id: string;
  actionType: "confirm_order" | "send_email" | "initiate_call" | "send_po";
  title: string;
  summary: string;
  details: { label: string; value: string }[];
  status: "pending" | "approved" | "rejected";
}

export interface AssistantMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  language: LanguageCode;
  timestamp: string;
  toolTraces?: ToolTrace[];
  confirmation?: PendingConfirmation;
}

export interface StoreSettings {
  storeName: string;
  ownerName: string;
  phone: string;
  email: string;
  address: string;
  gstin: string;
  currency: "INR";
  preferredLanguage: LanguageCode;
  ollamaModel: string;
  emailProvider: "mock" | "smtp" | "resend";
  telephonyProvider: "simulated" | "twilio" | "exotel";
  lowStockAlerts: boolean;
  dailySummaryEmail: boolean;
  autoBackup: boolean;
}
