import * as React from "react";
import { useStore } from "@/context/StoreContext";
import { useToast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import { PageHeader, StatusBadge } from "@/components/shared";
import { Button } from "@/components/ui/button";
import type { LanguageCode } from "@/types";

export function SettingsPage() {
  const { settings, updateSettings } = useStore();
  const { pushToast } = useToast();
  const [form, setForm] = React.useState(settings);
  const [mcpServers, setMcpServers] = React.useState<
    { name: string; tools: number; transport: string; status: string }[]
  >([]);

  React.useEffect(() => {
    setForm(settings);
  }, [settings]);

  React.useEffect(() => {
    api
      .getMcpStatus()
      .then((res) => setMcpServers(res.servers))
      .catch(() => setMcpServers([]));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await updateSettings(form);
      pushToast({
        title: "Settings saved",
        description: "Store profile and preferences persisted in SQLite.",
        tone: "success",
      });
    } catch (err) {
      pushToast({
        title: "Save failed",
        description: err instanceof Error ? err.message : "Could not save settings",
        tone: "error",
      });
    }
  };

  const handleBackup = async () => {
    try {
      const res = await api.createBackup();
      pushToast({
        title: res.backed_up ? "Backup created" : "Backup info",
        description: res.backup_file ? `Saved ${res.backup_file}` : "Database backup checked.",
        tone: "success",
      });
    } catch (err) {
      pushToast({
        title: "Backup failed",
        description: err instanceof Error ? err.message : "Could not create backup",
        tone: "error",
      });
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Settings"
        subtitle="Store profile, language, local AI model, MCP server status, and backups"
      />

      <form onSubmit={handleSave} className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <section className="rounded-xl border border-[#E7EBE8] bg-white p-5 space-y-4 lg:col-span-2">
          <h2 className="text-[15px] font-medium text-[#202824]">Store profile</h2>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="set-store" className="mb-1 block text-xs font-medium text-[#78827D]">
                Store name
              </label>
              <input
                id="set-store"
                value={form.storeName}
                onChange={(e) => setForm((s) => ({ ...s, storeName: e.target.value }))}
                className="h-9 w-full rounded-lg border border-[#E7EBE8] px-3 text-sm"
              />
            </div>
            <div>
              <label htmlFor="set-owner" className="mb-1 block text-xs font-medium text-[#78827D]">
                Owner name
              </label>
              <input
                id="set-owner"
                value={form.ownerName}
                onChange={(e) => setForm((s) => ({ ...s, ownerName: e.target.value }))}
                className="h-9 w-full rounded-lg border border-[#E7EBE8] px-3 text-sm"
              />
            </div>
            <div>
              <label htmlFor="set-phone" className="mb-1 block text-xs font-medium text-[#78827D]">
                Phone
              </label>
              <input
                id="set-phone"
                value={form.phone}
                onChange={(e) => setForm((s) => ({ ...s, phone: e.target.value }))}
                className="h-9 w-full rounded-lg border border-[#E7EBE8] px-3 text-sm"
              />
            </div>
            <div>
              <label htmlFor="set-email" className="mb-1 block text-xs font-medium text-[#78827D]">
                Store email
              </label>
              <input
                id="set-email"
                type="email"
                value={form.email}
                onChange={(e) => setForm((s) => ({ ...s, email: e.target.value }))}
                className="h-9 w-full rounded-lg border border-[#E7EBE8] px-3 text-sm"
              />
            </div>
            <div className="sm:col-span-2">
              <label htmlFor="set-addr" className="mb-1 block text-xs font-medium text-[#78827D]">
                Store address
              </label>
              <textarea
                id="set-addr"
                rows={2}
                value={form.address}
                onChange={(e) => setForm((s) => ({ ...s, address: e.target.value }))}
                className="w-full rounded-lg border border-[#E7EBE8] p-3 text-sm"
              />
            </div>
            <div>
              <label htmlFor="set-lang" className="mb-1 block text-xs font-medium text-[#78827D]">
                Preferred language
              </label>
              <select
                id="set-lang"
                value={form.preferredLanguage}
                onChange={(e) =>
                  setForm((s) => ({ ...s, preferredLanguage: e.target.value as LanguageCode }))
                }
                className="h-9 w-full rounded-lg border border-[#E7EBE8] bg-white px-3 text-sm"
              >
                <option value="hinglish">Hinglish</option>
                <option value="hi">Hindi</option>
                <option value="en">English</option>
                <option value="kn">Kannada</option>
              </select>
            </div>
            <div>
              <label htmlFor="set-curr" className="mb-1 block text-xs font-medium text-[#78827D]">
                Currency
              </label>
              <input
                id="set-curr"
                readOnly
                value="INR (₹)"
                className="h-9 w-full rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] px-3 text-sm text-[#78827D]"
              />
            </div>
          </div>

          <h2 className="pt-3 text-[15px] font-medium text-[#202824]">AI & Integration settings</h2>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <label htmlFor="set-model" className="mb-1 block text-xs font-medium text-[#78827D]">
                Ollama model
              </label>
              <input
                id="set-model"
                value={form.ollamaModel}
                onChange={(e) => setForm((s) => ({ ...s, ollamaModel: e.target.value }))}
                className="h-9 w-full rounded-lg border border-[#E7EBE8] px-3 font-mono-num text-xs"
              />
            </div>
            <div>
              <label htmlFor="set-email-prov" className="mb-1 block text-xs font-medium text-[#78827D]">
                Email adapter
              </label>
              <select
                id="set-email-prov"
                value={form.emailProvider}
                onChange={(e) =>
                  setForm((s) => ({
                    ...s,
                    emailProvider: e.target.value as "mock" | "smtp" | "resend",
                  }))
                }
                className="h-9 w-full rounded-lg border border-[#E7EBE8] bg-white px-3 text-sm"
              >
                <option value="mock">Mock local outbox</option>
                <option value="smtp">SMTP</option>
                <option value="resend">Resend API</option>
              </select>
            </div>
            <div>
              <label htmlFor="set-tel-prov" className="mb-1 block text-xs font-medium text-[#78827D]">
                Telephony adapter
              </label>
              <select
                id="set-tel-prov"
                value={form.telephonyProvider}
                onChange={(e) =>
                  setForm((s) => ({
                    ...s,
                    telephonyProvider: e.target.value as "simulated" | "twilio" | "exotel",
                  }))
                }
                className="h-9 w-full rounded-lg border border-[#E7EBE8] bg-white px-3 text-sm"
              >
                <option value="simulated">Simulated mode</option>
                <option value="twilio">Twilio (Future)</option>
                <option value="exotel">Exotel (Future)</option>
              </select>
            </div>
          </div>

          <div className="flex flex-wrap gap-6 pt-2 text-xs">
            <label className="inline-flex items-center gap-2">
              <input
                type="checkbox"
                checked={form.lowStockAlerts}
                onChange={(e) => setForm((s) => ({ ...s, lowStockAlerts: e.target.checked }))}
                className="accent-[#327A68]"
              />
              Low-stock alerts
            </label>
            <label className="inline-flex items-center gap-2">
              <input
                type="checkbox"
                checked={form.dailySummaryEmail}
                onChange={(e) => setForm((s) => ({ ...s, dailySummaryEmail: e.target.checked }))}
                className="accent-[#327A68]"
              />
              Daily summary notification
            </label>
            <label className="inline-flex items-center gap-2">
              <input
                type="checkbox"
                checked={form.autoBackup}
                onChange={(e) => setForm((s) => ({ ...s, autoBackup: e.target.checked }))}
                className="accent-[#327A68]"
              />
              Automatic local database backup
            </label>
          </div>

          <div className="pt-2">
            <Button type="submit">Save settings</Button>
          </div>
        </section>

        <section className="rounded-xl border border-[#E7EBE8] bg-white p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-[15px] font-medium text-[#202824]">MCP server status</h2>
            <span className="font-mono-num text-xs text-[#78827D]">58 tools</span>
          </div>
          <ul className="divide-y divide-[#E7EBE8]">
            {mcpServers.map((srv) => (
              <li key={srv.name} className="flex items-center justify-between py-2.5 text-xs">
                <div>
                  <p className="font-medium text-[#202824]">{srv.name}</p>
                  <p className="text-[#78827D]">
                    {srv.tools} tools · {srv.transport}
                  </p>
                </div>
                <StatusBadge label={srv.status} tone="info" />
              </li>
            ))}
          </ul>

          <div className="border-t border-[#E7EBE8] pt-4">
            <h3 className="text-xs font-medium text-[#202824]">Data backup</h3>
            <p className="mt-1 text-xs text-[#78827D]">
              Create a local SQLite backup snapshot in backend storage.
            </p>
            <Button
              variant="secondary"
              size="sm"
              className="mt-3 w-full"
              onClick={() => void handleBackup()}
            >
              Create backup snapshot
            </Button>
          </div>
        </section>
      </form>
    </div>
  );
}
