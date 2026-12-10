import * as React from "react";
import { Mic, Send, Cpu, CheckCircle2 } from "lucide-react";
import { useStore } from "@/context/StoreContext";
import { useToast } from "@/components/ui/toast";
import { formatINR } from "@/lib/format";
import {
  ConfirmationPanel,
  DropdownSelect,
  PageHeader,
  StatusBadge,
} from "@/components/shared";
import { Button } from "@/components/ui/button";
import type { AssistantMessage, LanguageCode, ToolTrace } from "@/types";

const SUGGESTED_PROMPTS = [
  "Bhaiya Rahul ko 2 Maggi aur ek litre doodh de do.",
  "Rahul ka last order kya tha?",
  "Kaunse products khatam hone wale hain?",
  "Last 2 months ka sales comparison batao",
  "Amul milk ka stock kam hai. Supplier ko reorder message bana do.",
];

export function AssistantPage() {
  const { messages, setMessages, products, customers, orders, createOrder } = useStore();
  const { pushToast } = useToast();
  const [input, setInput] = React.useState("");
  const [language, setLanguage] = React.useState<LanguageCode>("hinglish");
  const [isProcessing, setIsProcessing] = React.useState(false);
  const [listening, setListening] = React.useState(false);
  const inputId = React.useId();

  const simulateAssistantReply = (query: string) => {
    setIsProcessing(true);
    window.setTimeout(() => {
      const lower = query.toLowerCase();
      let reply: AssistantMessage;

      if (lower.includes("khatam") || lower.includes("low") || lower.includes("stock")) {
        const low = products.filter((p) => p.stockQuantity <= p.minStockLevel);
        const list = low
          .map((p) => `${p.name} (${p.stockQuantity} ${p.unit}, min ${p.minStockLevel})`)
          .join("; ");
        reply = {
          id: `msg-${Date.now()}`,
          role: "assistant",
          language,
          timestamp: new Date().toISOString(),
          content:
            low.length > 0
              ? `Abhi ${low.length} products minimum stock se neeche hain: ${list}. Kya main supplier ke liye reorder draft bana doon?`
              : "Abhi sabhi products sufficient stock mein hain.",
          toolTraces: [
            {
              server: "Inventory MCP",
              tool: "get_low_stock_products",
              status: "completed",
              summary: `Found ${low.length} low-stock SKUs`,
              durationMs: 22,
            },
          ],
        };
      } else if (lower.includes("last order") || lower.includes("rahul ka")) {
        const rahul = customers.find((c) => c.name.toLowerCase().includes("rahul"));
        const lastOrder = orders.find((o) => o.customerId === rahul?.id);
        reply = {
          id: `msg-${Date.now()}`,
          role: "assistant",
          language,
          timestamp: new Date().toISOString(),
          content: lastOrder
            ? `Rahul Verma ka last order ${lastOrder.orderNumber} tha (${formatINR(lastOrder.totalAmount)}, status: ${lastOrder.paymentStatus}): ${lastOrder.items.map((i) => `${i.quantity}x ${i.productName}`).join(", ")}.`
            : "Rahul Verma ka koi previous order record nahi mila.",
          toolTraces: [
            {
              server: "Customer MCP",
              tool: "get_customer_history",
              status: "completed",
              summary: lastOrder ? `Retrieved ${lastOrder.orderNumber}` : "No prior orders",
              durationMs: 28,
            },
          ],
        };
      } else if (lower.includes("maggi") || lower.includes("doodh") || lower.includes("milk")) {
        const traces: ToolTrace[] = [
          {
            server: "Customer MCP",
            tool: "search_customer",
            status: "completed",
            summary: "Matched Rahul Verma",
            durationMs: 18,
          },
          {
            server: "Inventory MCP",
            tool: "check_stock",
            status: "completed",
            summary: "Maggi & Amul Taaza verified in stock",
            durationMs: 25,
          },
          {
            server: "Billing MCP",
            tool: "calculate_bill",
            status: "completed",
            summary: "Backend verified total: ₹82",
            durationMs: 16,
          },
        ];
        reply = {
          id: `msg-${Date.now()}`,
          role: "assistant",
          language,
          timestamp: new Date().toISOString(),
          content:
            "Rahul Verma ke order mein 2 Maggi 70g aur 1 litre Amul Taaza Milk add kiya hai. Verified total ₹82. Confirm kar doon?",
          toolTraces: traces,
          confirmation: {
            id: `conf-${Date.now()}`,
            actionType: "confirm_order",
            title: "Confirm customer order",
            summary: "Order will deduct stock and generate invoice upon approval.",
            details: [
              { label: "Customer", value: "Rahul Verma" },
              { label: "Items", value: "2x Maggi 70g, 1x Amul Taaza Milk 1L" },
              { label: "Total", value: "₹82" },
              { label: "Payment", value: "Cash / UPI on confirm" },
            ],
            status: "pending",
          },
        };
      } else {
        reply = {
          id: `msg-${Date.now()}`,
          role: "assistant",
          language,
          timestamp: new Date().toISOString(),
          content:
            "Query receive ho gayi hai. Phase 4 mein local Ollama (Qwen3.5 4B) aur 6 MCP servers live connect hone ke baad har natural-language request directly backend tools execute karegi.",
          toolTraces: [
            {
              server: "Analytics MCP",
              tool: "get_daily_sales",
              status: "completed",
              summary: "Checked current store metrics",
              durationMs: 21,
            },
          ],
        };
      }

      setMessages((prev) => [...prev, reply]);
      setIsProcessing(false);
    }, 350);
  };

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || isProcessing) return;
    const userMsg: AssistantMessage = {
      id: `msg-${Date.now()}`,
      role: "user",
      content: trimmed,
      language,
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    simulateAssistantReply(trimmed);
  };

  const handleApprove = (messageId: string) => {
    setMessages((prev) =>
      prev.map((m) =>
        m.id === messageId && m.confirmation
          ? { ...m, confirmation: { ...m.confirmation, status: "approved" } }
          : m
      )
    );
    const maggi = products.find((p) => p.id === "prod-1");
    const milk = products.find((p) => p.id === "prod-2");
    if (maggi && milk) {
      createOrder({
        customerId: "cust-1",
        customerName: "Rahul Verma",
        status: "confirmed",
        paymentStatus: "paid",
        paymentMethod: "upi",
        source: "ai_assistant",
        subtotal: 82,
        discountAmount: 0,
        taxAmount: 0,
        totalAmount: 82,
        items: [
          {
            productId: maggi.id,
            productName: maggi.name,
            quantity: 2,
            unit: maggi.unit,
            unitPrice: maggi.sellingPrice,
            taxRate: maggi.taxRate,
            lineTotal: 28,
          },
          {
            productId: milk.id,
            productName: milk.name,
            quantity: 1,
            unit: milk.unit,
            unitPrice: milk.sellingPrice,
            taxRate: milk.taxRate,
            lineTotal: 54,
          },
        ],
      });
    }
    pushToast({
      title: "Order confirmed",
      description: "Stock updated and invoice recorded for Rahul Verma (₹82).",
      tone: "success",
    });
  };

  const handleReject = (messageId: string) => {
    setMessages((prev) =>
      prev.map((m) =>
        m.id === messageId && m.confirmation
          ? { ...m, confirmation: { ...m.confirmation, status: "rejected" } }
          : m
      )
    );
    pushToast({
      title: "Action cancelled",
      description: "No order was created and inventory was left unchanged.",
      tone: "info",
    });
  };

  return (
    <div className="flex h-[calc(100vh-7.5rem)] flex-col gap-4">
      <PageHeader
        title="AI Assistant"
        subtitle="Multilingual operational assistant backed by MCP tool execution"
        actions={
          <div className="flex items-center gap-2">
            <StatusBadge label="Qwen3.5 4B (Phase 4)" tone="info" />
            <DropdownSelect<LanguageCode>
              label="Assistant language"
              value={language}
              onChange={setLanguage}
              options={[
                { value: "hinglish", label: "Hinglish" },
                { value: "hi", label: "Hindi" },
                { value: "en", label: "English" },
                { value: "kn", label: "Kannada" },
              ]}
            />
          </div>
        }
      />

      <div className="grid min-h-0 flex-1 grid-cols-1 gap-4 lg:grid-cols-4">
        <div className="flex min-h-0 flex-col rounded-xl border border-[#E7EBE8] bg-white lg:col-span-3">
          <div className="flex-1 space-y-4 overflow-y-auto p-5">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={
                  msg.role === "user" ? "flex justify-end" : "flex justify-start"
                }
              >
                <div
                  className={
                    msg.role === "user"
                      ? "max-w-xl rounded-xl bg-[#202824] px-4 py-3 text-sm text-white"
                      : "w-full max-w-2xl rounded-xl border border-[#E7EBE8] bg-[#FAFBF9] px-4 py-3 text-sm text-[#202824]"
                  }
                >
                  <p className="leading-relaxed whitespace-pre-wrap">{msg.content}</p>

                  {msg.toolTraces && msg.toolTraces.length > 0 && (
                    <div className="mt-3 space-y-1.5 border-t border-[#E7EBE8] pt-2.5">
                      <p className="flex items-center gap-1.5 text-[11px] font-medium text-[#78827D]">
                        <Cpu className="h-3.5 w-3.5" strokeWidth={1.5} />
                        MCP tool activity
                      </p>
                      <ul className="space-y-1">
                        {msg.toolTraces.map((trace, idx) => (
                          <li
                            key={`${trace.tool}-${idx}`}
                            className="flex items-center justify-between gap-2 rounded-md bg-white px-2.5 py-1.5 text-xs border border-[#E7EBE8]"
                          >
                            <div className="flex items-center gap-2 min-w-0">
                              <CheckCircle2
                                className="h-3.5 w-3.5 shrink-0 text-[#327A68]"
                                strokeWidth={1.5}
                              />
                              <span className="font-mono-num text-[11px] text-[#202824]">
                                {trace.server} · {trace.tool}
                              </span>
                              <span className="truncate text-[#78827D]">{trace.summary}</span>
                            </div>
                            <span className="font-mono-num text-[11px] text-[#78827D]">
                              {trace.durationMs}ms
                            </span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {msg.confirmation && (
                    <ConfirmationPanel
                      title={msg.confirmation.title}
                      summary={msg.confirmation.summary}
                      details={msg.confirmation.details}
                      status={msg.confirmation.status}
                      onApprove={() => handleApprove(msg.id)}
                      onReject={() => handleReject(msg.id)}
                    />
                  )}
                </div>
              </div>
            ))}
            {isProcessing && (
              <div className="flex items-center gap-2 text-xs text-[#78827D]">
                <span>Checking store records via MCP tools</span>
              </div>
            )}
          </div>

          <form
            onSubmit={handleSend}
            className="flex items-center gap-2 border-t border-[#E7EBE8] p-3"
          >
            <label htmlFor={inputId} className="sr-only">
              Message to KiranaOS assistant
            </label>
            <Button
              type="button"
              variant={listening ? "primary" : "secondary"}
              size="icon"
              aria-label={listening ? "Stop voice input" : "Start voice input"}
              onClick={() => {
                setListening((v) => !v);
                if (!listening) {
                  setInput("Bhaiya Rahul ko 2 Maggi aur ek litre doodh de do.");
                }
              }}
            >
              <Mic className="h-4 w-4" strokeWidth={1.5} />
            </Button>
            <input
              id={inputId}
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && e.nativeEvent.isComposing) {
                  e.preventDefault();
                }
              }}
              placeholder="Type in Hindi, Hinglish, Kannada, or English"
              className="h-9 flex-1 rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] px-3 text-sm text-[#202824] placeholder:text-[#78827D] focus:bg-white focus-visible:outline-2 focus-visible:outline-[#327A68]"
            />
            <Button type="submit" disabled={!input.trim() || isProcessing}>
              <Send className="h-4 w-4" strokeWidth={1.5} />
              Send
            </Button>
          </form>
        </div>

        <aside className="rounded-xl border border-[#E7EBE8] bg-white p-4 overflow-y-auto">
          <h2 className="text-sm font-medium text-[#202824]">Suggested prompts</h2>
          <p className="mt-1 text-xs text-[#78827D]">
            Click any prompt to test an operational workflow
          </p>
          <ul className="mt-3 space-y-2">
            {SUGGESTED_PROMPTS.map((prompt) => (
              <li key={prompt}>
                <button
                  type="button"
                  onClick={() => setInput(prompt)}
                  className="w-full rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-2.5 text-left text-xs text-[#202824] transition-colors hover:bg-[#EDF3F0]"
                >
                  {prompt}
                </button>
              </li>
            ))}
          </ul>
        </aside>
      </div>
    </div>
  );
}
