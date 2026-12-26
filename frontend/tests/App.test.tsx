import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import App from "../src/App";
import { authApi } from "../src/lib/platformApi";

describe("App shell routing", () => {
  beforeEach(() => {
    vi.spyOn(authApi, "me").mockRejectedValue(new Error("unauthenticated"));
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders the landing page with synthetic demo label", async () => {
    render(
      <MemoryRouter initialEntries={["/"]}>
        <App />
      </MemoryRouter>
    );
    expect(screen.getByText("Demo data (synthetic)")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Find the idea behind the answer." })
    ).toBeInTheDocument();
    await waitFor(() => {
      expect(authApi.me).toHaveBeenCalled();
    });
  });

  it("renders 404 page for unknown routes", async () => {
    render(
      <MemoryRouter initialEntries={["/unknown-route"]}>
        <App />
      </MemoryRouter>
    );
    expect(screen.getByText("Page not found")).toBeInTheDocument();
    await waitFor(() => {
      expect(authApi.me).toHaveBeenCalled();
    });
  });
});
