import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import App from "../src/App";

describe("App shell routing", () => {
  it("renders the landing page with synthetic demo label", () => {
    render(
      <MemoryRouter initialEntries={["/"]}>
        <App />
      </MemoryRouter>
    );
    expect(screen.getByText("Demo data (synthetic)")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Find the idea behind the answer." })
    ).toBeInTheDocument();
  });

  it("renders 404 page for unknown routes", () => {
    render(
      <MemoryRouter initialEntries={["/unknown-route"]}>
        <App />
      </MemoryRouter>
    );
    expect(screen.getByText("Page not found")).toBeInTheDocument();
  });
});
