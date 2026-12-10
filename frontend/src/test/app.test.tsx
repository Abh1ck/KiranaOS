import { describe, it, expect } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import App from "@/App";
import { formatINR } from "@/lib/format";

describe("KiranaOS Phase 1 Frontend", () => {
  it("formats INR values cleanly without broken decimals", () => {
    expect(formatINR(450)).toBe("₹450");
    expect(formatINR(12480)).toBe("₹12,480");
    expect(formatINR(54.5, true)).toBe("₹54.5");
  });

  it("renders dashboard and navigates across core modules", () => {
    render(<App />);
    expect(screen.getByText("Store overview")).toBeInTheDocument();
    expect(screen.getByText("Sharma General Store")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("link", { name: "Inventory" }));
    expect(screen.getAllByText("Maggi 2-Minute Noodles 70g").length).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole("link", { name: "AI Assistant" }));
    expect(screen.getByText("Confirm customer order")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("link", { name: "Billing & POS" }));
    expect(screen.getByText("Current bill")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("link", { name: "Growth Insights" }));
    expect(screen.getByText("Current week vs previous week")).toBeInTheDocument();
  });

  it("adds items to POS cart and computes totals", () => {
    window.history.pushState({}, "", "/pos");
    render(<App />);
    const maggiBtn = screen.getByRole("button", { name: /Maggi 2-Minute Noodles 70g/i });
    fireEvent.click(maggiBtn);
    expect(screen.getByRole("button", { name: /Confirm sale/i })).toHaveTextContent("₹15.68");
  });
});
