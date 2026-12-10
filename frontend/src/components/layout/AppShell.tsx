import * as React from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  MessageSquare,
  ShoppingBag,
  Package,
  Users,
  ReceiptIndianRupee,
  PhoneCall,
  Truck,
  TrendingUp,
  FileBarChart,
  Settings,
  Search,
  Menu,
  X,
  Store,
  type LucideIcon,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";

interface NavGroup {
  label: string;
  items: {
    to: string;
    label: string;
    icon: LucideIcon;
  }[];
}

const NAV_GROUPS: NavGroup[] = [
  {
    label: "Workspace",
    items: [
      { to: "/", label: "Dashboard", icon: LayoutDashboard },
      { to: "/assistant", label: "AI Assistant", icon: MessageSquare },
      { to: "/pos", label: "Billing & POS", icon: ReceiptIndianRupee },
    ],
  },
  {
    label: "Operations",
    items: [
      { to: "/orders", label: "Orders", icon: ShoppingBag },
      { to: "/inventory", label: "Inventory", icon: Package },
      { to: "/customers", label: "Customers", icon: Users },
      { to: "/suppliers", label: "Suppliers", icon: Truck },
      { to: "/voice", label: "Voice & Calls", icon: PhoneCall },
    ],
  },
  {
    label: "Intelligence",
    items: [
      { to: "/growth", label: "Growth Insights", icon: TrendingUp },
      { to: "/reports", label: "Reports", icon: FileBarChart },
      { to: "/settings", label: "Settings", icon: Settings },
    ],
  },
];

export function AppShell({
  storeName,
  backendConnected = true,
  children,
}: {
  storeName: string;
  backendConnected?: boolean;
  children: React.ReactNode;
}) {
  const [mobileOpen, setMobileOpen] = React.useState(false);
  const [globalQuery, setGlobalQuery] = React.useState("");
  const location = useLocation();
  const navigate = useNavigate();

  React.useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  const handleGlobalSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const q = globalQuery.trim();
    if (!q) return;
    navigate(`/inventory?q=${encodeURIComponent(q)}`);
  };

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between px-3 py-4">
      <div>
        <div className="mb-5 flex items-center justify-between px-2">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#327A68] text-white">
              <Store className="h-4 w-4" strokeWidth={1.5} />
            </div>
            <div>
              <p className="text-[15px] font-semibold leading-tight text-[#202824]">KiranaOS</p>
              <p className="text-[11px] text-[#78827D] truncate max-w-[148px]">{storeName}</p>
            </div>
          </div>
          <button
            type="button"
            aria-label="Close navigation"
            onClick={() => setMobileOpen(false)}
            className="rounded-lg p-1.5 text-[#78827D] hover:bg-[#F7F8F7] lg:hidden"
          >
            <X className="h-4 w-4" strokeWidth={1.5} />
          </button>
        </div>

        <nav aria-label="Primary" className="space-y-5">
          {NAV_GROUPS.map((group) => (
            <div key={group.label}>
              <p className="mb-1.5 px-2.5 text-xs font-medium text-[#78827D]">{group.label}</p>
              <ul className="space-y-0.5">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <li key={item.to}>
                      <NavLink
                        to={item.to}
                        end={item.to === "/"}
                        className={({ isActive }) =>
                          cn(
                            "flex h-9 items-center gap-2.5 rounded-lg px-2.5 text-sm transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-[#327A68]",
                            isActive
                              ? "bg-[#EDF3F0] font-medium text-[#202824]"
                              : "font-normal text-[#56605B] hover:bg-[#F7F8F7] hover:text-[#202824]"
                          )
                        }
                      >
                        <Icon className="h-4 w-4 shrink-0" strokeWidth={1.5} />
                        <span className="truncate">{item.label}</span>
                      </NavLink>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </nav>
      </div>

      <div className="rounded-xl border border-[#E7EBE8] bg-[#F7F8F7] p-3">
        <div className="flex items-center gap-2">
          <span
            className={`h-2 w-2 rounded-full ${backendConnected ? "bg-[#327A68]" : "bg-[#8E3229]"}`}
            aria-hidden="true"
          />
          <span className="text-xs font-medium text-[#202824]">
            {backendConnected ? "FastAPI + SQLite live" : "Backend offline"}
          </span>
        </div>
        <p className="mt-1 text-[11px] leading-relaxed text-[#78827D]">
          {backendConnected
            ? "Database persistence active. MCP servers connect in Phase 3."
            : "Start FastAPI on port 8000 to sync live store records."}
        </p>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#F7F8F7] text-[#202824]">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-white focus:px-3 focus:py-2 focus:text-sm focus:font-medium focus:shadow"
      >
        Skip to main content
      </a>

      {/* Desktop fixed sidebar */}
      <aside className="hidden w-60 shrink-0 border-r border-[#E7EBE8] bg-white lg:block">
        <div className="sticky top-0 h-screen overflow-y-auto">{sidebarContent}</div>
      </aside>

      {/* Mobile / tablet drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-[#202824]/25"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-64 bg-white border-r border-[#E7EBE8]">
            {sidebarContent}
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-4 border-b border-[#E7EBE8] bg-white px-4 sm:px-6">
          <div className="flex items-center gap-3 min-w-0 flex-1">
            <button
              type="button"
              aria-label="Open navigation menu"
              onClick={() => setMobileOpen(true)}
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-[#E7EBE8] text-[#202824] hover:bg-[#F7F8F7] lg:hidden"
            >
              <Menu className="h-4 w-4" strokeWidth={1.5} />
            </button>
            <div role="search" className="w-full max-w-sm">
              <form onSubmit={handleGlobalSearch} className="relative">
                <label htmlFor="topbar-search" className="sr-only">
                  Search inventory or orders
                </label>
                <Search
                  className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#78827D]"
                  strokeWidth={1.5}
                  aria-hidden="true"
                />
                <input
                  id="topbar-search"
                  type="search"
                  value={globalQuery}
                  onChange={(e) => setGlobalQuery(e.target.value)}
                  placeholder="Search products, SKU"
                  autoCorrect="off"
                  autoCapitalize="none"
                  spellCheck={false}
                  className="h-9 w-full rounded-lg border border-[#E7EBE8] bg-[#F7F8F7] pl-9 pr-3 text-sm text-[#202824] placeholder:text-[#78827D] focus:bg-white focus-visible:outline-2 focus-visible:outline-[#327A68]"
                />
              </form>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate("/assistant")}
              className="hidden sm:inline-flex"
            >
              <MessageSquare className="h-3.5 w-3.5" strokeWidth={1.5} />
              Ask assistant
            </Button>
            <Button size="sm" onClick={() => navigate("/pos")}>
              New bill
            </Button>
          </div>
        </header>

        <main id="main-content" tabIndex={-1} className="mx-auto w-full max-w-[1440px] flex-1 p-4 sm:p-6">
          {children}
        </main>
      </div>
    </div>
  );
}
