import React from "react";
import fs from "node:fs";
import path from "node:path";
import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AppSidebar } from "./AppSidebar";

vi.mock("next/navigation", () => ({
  usePathname: () => "/dashboard",
  useRouter: () => ({ push: vi.fn() }),
}));

vi.mock("@tanstack/react-query", () => ({
  useQueryClient: () => ({ clear: vi.fn() }),
}));

describe("AppSidebar", () => {
  it("keeps sidebar sticky to viewport in navigation.module.css", () => {
    const css = fs.readFileSync(path.join(__dirname, "navigation.module.css"), "utf8");
    expect(css).toContain("height: 100vh;");
    expect(css).toContain("align-self: flex-start;");
    expect(css).toContain("overflow-y: auto;");
  });

  it("toggles between expanded sidebar and collapsed rail", () => {
    render(<AppSidebar userRole="commercial_analyst" />);

    const hideBtn = screen.getByRole("button", { name: "Hide navigation sidebar" });
    expect(screen.getByRole("complementary", { name: "Main Application Navigation" })).toBeDefined();

    fireEvent.click(hideBtn);
    expect(screen.queryByRole("complementary", { name: "Main Application Navigation" })).toBeNull();

    const showBtn = screen.getByRole("button", { name: "Show navigation sidebar" });
    fireEvent.click(showBtn);
    expect(screen.getByRole("complementary", { name: "Main Application Navigation" })).toBeDefined();
  });
});
