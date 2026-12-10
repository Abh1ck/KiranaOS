import { BrowserRouter, Route, Routes, Navigate } from "react-router-dom";
import { StoreProvider, useStore } from "@/context/StoreContext";
import { ToastProvider } from "@/components/ui/toast";
import { AppShell } from "@/components/layout/AppShell";
import { DashboardPage } from "@/pages/DashboardPage";
import { AssistantPage } from "@/pages/AssistantPage";
import { OrdersPage } from "@/pages/OrdersPage";
import { InventoryPage } from "@/pages/InventoryPage";
import { CustomersPage } from "@/pages/CustomersPage";
import { BillingPosPage } from "@/pages/BillingPosPage";
import { VoiceCallsPage } from "@/pages/VoiceCallsPage";
import { SuppliersPage } from "@/pages/SuppliersPage";
import { GrowthInsightsPage } from "@/pages/GrowthInsightsPage";
import { ReportsPage } from "@/pages/ReportsPage";
import { SettingsPage } from "@/pages/SettingsPage";

function AppRoutes() {
  const { settings, backendConnected } = useStore();
  return (
    <AppShell storeName={settings.storeName} backendConnected={backendConnected}>
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/assistant" element={<AssistantPage />} />
        <Route path="/orders" element={<OrdersPage />} />
        <Route path="/inventory" element={<InventoryPage />} />
        <Route path="/customers" element={<CustomersPage />} />
        <Route path="/pos" element={<BillingPosPage />} />
        <Route path="/voice" element={<VoiceCallsPage />} />
        <Route path="/suppliers" element={<SuppliersPage />} />
        <Route path="/growth" element={<GrowthInsightsPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AppShell>
  );
}

export function App() {
  return (
    <ToastProvider>
      <StoreProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </StoreProvider>
    </ToastProvider>
  );
}

export default App;
