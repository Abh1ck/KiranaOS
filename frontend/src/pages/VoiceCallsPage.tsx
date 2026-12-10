import * as React from "react";
import { Mic, PhoneCall, CalendarClock, ShieldAlert } from "lucide-react";
import { useStore } from "@/context/StoreContext";
import { useToast } from "@/components/ui/toast";
import { formatDateTime, formatINR } from "@/lib/format";
import {
  ConfirmationPanel,
  DropdownSelect,
  PageHeader,
  StatusBadge,
} from "@/components/shared";
import { Button } from "@/components/ui/button";
import type { CallLog, LanguageCode } from "@/types";

export function VoiceCallsPage() {
  const { customers, callLogs, initiateCall, reminders, addReminder, settings } = useStore();
  const { pushToast } = useToast();
  const [voiceLang, setVoiceLang] = React.useState<LanguageCode>("hi");
  const [transcript, setTranscript] = React.useState(
    "Bhaiya Rahul ko 2 Maggi aur ek litre doodh de do."
  );
  const [selectedCustomerId, setSelectedCustomerId] = React.useState("");
  const [pendingCall, setPendingCall] = React.useState<boolean>(false);
  const [activeCall, setActiveCall] = React.useState<CallLog | null>(null);
  const [scheduleTime, setScheduleTime] = React.useState("2026-12-11T10:00");

  React.useEffect(() => {
    if (!selectedCustomerId && customers.length > 0) {
      setSelectedCustomerId(customers[0].id);
    }
  }, [customers, selectedCustomerId]);

  React.useEffect(() => {
    if (!activeCall && callLogs.length > 0) {
      setActiveCall(callLogs[0]);
    }
  }, [callLogs, activeCall]);

  const targetCustomer = customers.find((c) => c.id === selectedCustomerId);
  const generatedScript = targetCustomer
    ? `Namaste ${targetCustomer.name.split(" ")[0]} ji, ${settings.storeName} se bol rahe hain. Aapka ${formatINR(targetCustomer.outstandingBalance)} ka pending bill hai. Kya aap payment karna chahenge?`
    : "";

  const handleConfirmCall = async () => {
    if (!targetCustomer) return;
    try {
      const created = await initiateCall({
        customerId: targetCustomer.id,
        language: voiceLang,
        script: generatedScript,
      });
      setActiveCall(created);
      setPendingCall(false);
      pushToast({
        title: "Simulated call completed",
        description: `Transcript saved to SQLite for ${targetCustomer.name}`,
        tone: "success",
      });
    } catch (err) {
      setPendingCall(false);
      pushToast({
        title: "Call blocked",
        description: err instanceof Error ? err.message : "Could not initiate call",
        tone: "warning",
      });
    }
  };

  const handleScheduleReminder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!targetCustomer) return;
    try {
      await addReminder({
        customerId: targetCustomer.id,
        channel: targetCustomer.callConsent ? "call" : "email",
        scheduledFor: scheduleTime,
      });
      pushToast({
        title: "Reminder scheduled",
        description: `Saved for ${targetCustomer.name}`,
        tone: "success",
      });
    } catch (err) {
      pushToast({
        title: "Schedule failed",
        description: err instanceof Error ? err.message : "Could not save reminder",
        tone: "error",
      });
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Voice & Calls"
        subtitle="Multilingual voice capture, payment reminder calls, and consent-verified logs"
        actions={
          <div className="flex items-center gap-2">
            <StatusBadge
              label={`Provider: ${settings.telephonyProvider === "simulated" ? "Simulated mode" : settings.telephonyProvider}`}
              tone="info"
            />
            <DropdownSelect<LanguageCode>
              label="Voice language"
              value={voiceLang}
              onChange={setVoiceLang}
              options={[
                { value: "hi", label: "Hindi" },
                { value: "hinglish", label: "Hinglish" },
                { value: "kn", label: "Kannada" },
                { value: "en", label: "English" },
              ]}
            />
          </div>
        }
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-[#E7EBE8] bg-white p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-[15px] font-medium text-[#202824]">Voice assistant capture</h2>
              <p className="text-xs text-[#78827D]">
                Supports English, Hindi, Hinglish, and Kannada with text fallback
              </p>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() =>
                pushToast({
                  title: "Microphone adapter ready",
                  description: "Live STT/TTS binds in Phase 6.",
                  tone: "info",
                })
              }
            >
              <Mic className="h-3.5 w-3.5" strokeWidth={1.5} />
              Speak
            </Button>
          </div>

          <div>
            <label htmlFor="voice-transcript" className="mb-1 block text-xs font-medium text-[#78827D]">
              Speech transcription
            </label>
            <textarea
              id="voice-transcript"
              rows={3}
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              className="w-full rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3 text-sm text-[#202824]"
            />
          </div>

          <div className="rounded-lg border border-[#E7EBE8] bg-[#FAFBF9] p-3 text-xs text-[#202824]">
            <p className="font-medium">Spoken response preview</p>
            <p className="mt-1 text-[#78827D]">
              Live voice synthesis connects in Phase 6. Outbound call logging below is connected to SQLite.
            </p>
          </div>
        </section>

        <section className="rounded-xl border border-[#E7EBE8] bg-white p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-[15px] font-medium text-[#202824]">Outbound payment reminder call</h2>
              <p className="text-xs text-[#78827D]">Consent check & merchant approval required</p>
            </div>
            <StatusBadge label="Simulated adapter" tone="info" />
          </div>

          <div>
            <label htmlFor="call-customer" className="mb-1 block text-xs font-medium text-[#78827D]">
              Customer with pending balance
            </label>
            <select
              id="call-customer"
              value={selectedCustomerId}
              onChange={(e) => {
                setSelectedCustomerId(e.target.value);
                setPendingCall(false);
              }}
              className="h-9 w-full rounded-lg border border-[#E7EBE8] bg-white px-3 text-sm"
            >
              {customers.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} — Balance {formatINR(c.outstandingBalance)} (Consent:{" "}
                  {c.callConsent ? "Yes" : "No"})
                </option>
              ))}
            </select>
          </div>

          {targetCustomer && !targetCustomer.callConsent && (
            <div className="flex items-start gap-2 rounded-lg border border-[#E7C9C5] bg-[#F8E9E7] p-3 text-xs text-[#8E3229]">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" strokeWidth={1.5} />
              <span>
                {targetCustomer.name} has not granted call consent. Backend will reject outbound calls for this customer.
              </span>
            </div>
          )}

          {targetCustomer && (
            <div className="rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] p-3 text-xs">
              <p className="font-medium text-[#202824]">Call script ({voiceLang.toUpperCase()})</p>
              <p className="mt-1 text-[#78827D]">{generatedScript}</p>
            </div>
          )}

          <div className="flex flex-wrap gap-2">
            <Button
              disabled={!targetCustomer || targetCustomer.outstandingBalance <= 0}
              onClick={() => setPendingCall(true)}
            >
              <PhoneCall className="h-4 w-4" strokeWidth={1.5} />
              Prepare outbound call
            </Button>
          </div>

          {pendingCall && targetCustomer && (
            <ConfirmationPanel
              title="Approve simulated reminder call"
              summary="Verify customer consent and pending amount before placing call."
              details={[
                { label: "Customer", value: targetCustomer.name },
                { label: "Pending Bill", value: formatINR(targetCustomer.outstandingBalance) },
                { label: "Call Consent", value: targetCustomer.callConsent ? "Verified" : "Denied" },
                { label: "Provider", value: settings.telephonyProvider },
              ]}
              status="pending"
              approveLabel="Start simulated call"
              onApprove={() => void handleConfirmCall()}
              onReject={() => setPendingCall(false)}
            />
          )}
        </section>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <section className="rounded-xl border border-[#E7EBE8] bg-white p-5 lg:col-span-2">
          <h2 className="mb-3 text-[15px] font-medium text-[#202824]">Call history & transcripts</h2>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <ul className="divide-y divide-[#E7EBE8] rounded-xl border border-[#E7EBE8]">
              {callLogs.map((log) => (
                <li key={log.id}>
                  <button
                    type="button"
                    onClick={() => setActiveCall(log)}
                    className={`w-full p-3 text-left transition-colors ${
                      activeCall?.id === log.id ? "bg-[#EDF3F0]" : "hover:bg-[#F7F8F7]"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium text-[#202824]">{log.customerName}</span>
                      <StatusBadge label={log.outcome.replace("_", " ")} tone="info" />
                    </div>
                    <p className="mt-1 text-xs text-[#78827D] tabular-nums">
                      {log.durationSeconds}s · {formatDateTime(log.startedAt)}
                    </p>
                  </button>
                </li>
              ))}
            </ul>

            <div className="rounded-xl border border-[#E7EBE8] bg-[#FAFBF9] p-4">
              {activeCall ? (
                <div className="space-y-2 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-medium text-[#202824]">
                      Transcript · {activeCall.customerName}
                    </span>
                    <StatusBadge
                      label={activeCall.isSimulated ? "Simulated" : "Live"}
                      tone="neutral"
                    />
                  </div>
                  <pre className="whitespace-pre-wrap font-sans leading-relaxed text-[#535D58]">
                    {activeCall.transcript}
                  </pre>
                </div>
              ) : (
                <p className="text-xs text-[#78827D]">Select a call log to view its transcript.</p>
              )}
            </div>
          </div>
        </section>

        <section className="rounded-xl border border-[#E7EBE8] bg-white p-5 space-y-4">
          <h2 className="text-[15px] font-medium text-[#202824]">Scheduled reminders</h2>
          <form onSubmit={handleScheduleReminder} className="space-y-2">
            <label htmlFor="rem-time" className="block text-xs text-[#78827D]">
              Schedule follow-up for selected customer
            </label>
            <input
              id="rem-time"
              type="datetime-local"
              value={scheduleTime}
              onChange={(e) => setScheduleTime(e.target.value)}
              className="h-9 w-full rounded-lg border border-[#E7EBE8] px-3 text-xs"
            />
            <Button type="submit" variant="secondary" size="sm" className="w-full">
              <CalendarClock className="h-3.5 w-3.5" strokeWidth={1.5} />
              Schedule reminder
            </Button>
          </form>

          <ul className="divide-y divide-[#E7EBE8]">
            {reminders.map((r) => (
              <li key={r.id} className="py-2.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-medium text-[#202824]">{r.customerName}</span>
                  <StatusBadge label={r.channel} tone="info" />
                </div>
                <p className="mt-0.5 text-[#78827D] tabular-nums">
                  {formatINR(r.amount)} · {formatDateTime(r.scheduledFor)}
                </p>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
