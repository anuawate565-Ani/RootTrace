import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { ConceptMapPage } from "../src/routes/ConceptMapPage";
import { catalogApi } from "../src/lib/platformApi";

vi.mock("../src/lib/auth", () => ({
  useAuth: () => ({
    user: { id: 1, display_name: "Teacher Reviewer", role: "teacher" },
  }),
}));

describe("ConceptMapPage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders empty state when catalogue has zero concepts", async () => {
    vi.spyOn(catalogApi, "concepts").mockResolvedValue({ nodes: [], edges: [] });
    render(
      <MemoryRouter>
        <ConceptMapPage />
      </MemoryRouter>
    );
    expect(await screen.findByText(/No concepts are currently loaded/i)).toBeInTheDocument();
  });

  it("renders error state with working retry button", async () => {
    const spy = vi
      .spyOn(catalogApi, "concepts")
      .mockRejectedValueOnce(new Error("network down"))
      .mockResolvedValueOnce({
        nodes: [
          {
            id: 1,
            code: "F2",
            name: "Numerator and denominator",
            grade_level: 5,
            topic_slug: "c5-fractions",
            visual_model_key: "fractions",
            status: "draft",
            question_codes: ["D01"],
          },
        ],
        edges: [],
      });

    render(
      <MemoryRouter>
        <ConceptMapPage />
      </MemoryRouter>
    );
    const retry = await screen.findByRole("button", { name: "Retry" });
    fireEvent.click(retry);
    expect(
      await screen.findByRole("heading", { name: "Numerator and denominator" })
    ).toBeInTheDocument();
    expect(spy).toHaveBeenCalledTimes(2);
  });

  it("shows draft vs approved counts and validates rationale before review", async () => {
    vi.spyOn(catalogApi, "concepts").mockResolvedValue({
      nodes: [
        {
          id: 1,
          code: "F2",
          name: "Top and bottom counts",
          grade_level: 5,
          topic_slug: "c5-fractions",
          visual_model_key: "fractions",
          status: "draft",
          question_codes: ["D01"],
        },
        {
          id: 2,
          code: "F5",
          name: "Comparing unlike fractions",
          grade_level: 6,
          topic_slug: "c6-fractions",
          visual_model_key: "fractions",
          status: "draft",
          question_codes: ["D02"],
        },
      ],
      edges: [
        {
          id: 10,
          from_code: "F2",
          to_code: "F5",
          rationale: "draft rationale",
          status: "draft",
          reviewer_1: null,
          reviewer_2: null,
          reviewed_on: null,
        },
      ],
    });
    const reviewSpy = vi.spyOn(catalogApi, "reviewEdge").mockResolvedValue({
      id: 10,
      status: "draft",
      rationale: "Checked against curriculum plan.",
      reviewer_1: "Teacher Reviewer",
      reviewer_2: null,
      reviewed_on: null,
    });

    render(
      <MemoryRouter>
        <ConceptMapPage />
      </MemoryRouter>
    );

    expect(await screen.findByText("Dashed = Draft (1)")).toBeInTheDocument();
    expect(screen.getByText("Solid = Approved (0)")).toBeInTheDocument();

    // Missing rationale shows validation message and does not call API
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    expect(await screen.findByText(/at least 8 characters/i)).toBeInTheDocument();
    expect(reviewSpy).not.toHaveBeenCalled();

    // Valid rationale submits review
    fireEvent.change(screen.getByPlaceholderText(/Review rationale/i), {
      target: { value: "Checked against curriculum plan." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    await waitFor(() => {
      expect(reviewSpy).toHaveBeenCalledWith(10, {
        action: "approve",
        reviewer_name: "Teacher Reviewer",
        rationale: "Checked against curriculum plan.",
      });
    });

    // Keyboard Space selects F5 node
    const f5Node = screen.getByRole("button", { name: /F5/i });
    fireEvent.keyDown(f5Node, { key: " " });
    expect(screen.getByRole("heading", { name: "Comparing unlike fractions" })).toBeInTheDocument();

    // Accessible list view renders concepts without requiring SVG horizontal scroll
    fireEvent.click(screen.getByRole("button", { name: "List view (accessible)" }));
    expect(screen.getByLabelText("Concept list by grade")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /F2 — Top and bottom counts/i }));
    expect(screen.getByRole("heading", { name: "Top and bottom counts" })).toBeInTheDocument();
  });
});
