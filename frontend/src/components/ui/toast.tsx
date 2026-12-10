import * as React from "react";
import { CheckCircle2, AlertTriangle, Info, X } from "lucide-react";

export interface ToastItem {
  id: string;
  title: string;
  description?: string;
  tone?: "success" | "warning" | "info" | "error";
}

interface ToastContextValue {
  pushToast: (toast: Omit<ToastItem, "id">) => void;
}

const ToastContext = React.createContext<ToastContextValue | null>(null);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = React.useState<ToastItem[]>([]);

  const pushToast = React.useCallback((toast: Omit<ToastItem, "id">) => {
    const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
    setToasts((prev) => [...prev.slice(-2), { ...toast, id }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((item) => item.id !== id));
    }, 3600);
  }, []);

  const dismiss = (id: string) => {
    setToasts((prev) => prev.filter((item) => item.id !== id));
  };

  return (
    <ToastContext.Provider value={{ pushToast }}>
      {children}
      <div
        aria-live="polite"
        aria-atomic="false"
        className="fixed bottom-4 right-4 z-[60] flex w-80 flex-col gap-2"
      >
        {toasts.map((item) => {
          const Icon =
            item.tone === "warning" || item.tone === "error"
              ? AlertTriangle
              : item.tone === "info"
                ? Info
                : CheckCircle2;
          const iconColor =
            item.tone === "error"
              ? "text-[#9A382F]"
              : item.tone === "warning"
                ? "text-[#8A6116]"
                : item.tone === "info"
                  ? "text-[#547BA6]"
                  : "text-[#327A68]";

          return (
            <div
              key={item.id}
              role="status"
              className="flex items-start gap-3 rounded-xl border border-[#E7EBE8] bg-white p-3.5 shadow-[0_8px_24px_rgba(0,0,0,0.06)]"
            >
              <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${iconColor}`} strokeWidth={1.5} />
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium text-[#202824]">{item.title}</p>
                {item.description && (
                  <p className="mt-0.5 text-xs text-[#78827D]">{item.description}</p>
                )}
              </div>
              <button
                type="button"
                aria-label="Dismiss notification"
                onClick={() => dismiss(item.id)}
                className="rounded p-1 text-[#78827D] hover:bg-[#F7F8F7] hover:text-[#202824]"
              >
                <X className="h-3.5 w-3.5" strokeWidth={1.5} />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = React.useContext(ToastContext);
  if (!ctx) {
    throw new Error("useToast must be used within ToastProvider");
  }
  return ctx;
}
