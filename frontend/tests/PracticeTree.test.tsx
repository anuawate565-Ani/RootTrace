import { fireEvent, render, screen } from "@testing-library/react";
import { vi } from "vitest";
import { PracticeTree } from "../src/routes/student/PracticeTree";

it("offers practice until the day counts and keeps the tree after a gap", () => {
  const onPractice = vi.fn();
  const growth = { days: 6, streak: 0, best: 4, today: false };
  const { rerender } = render(<PracticeTree growth={growth} onPractice={onPractice} />);
  expect(screen.getByText(/1 more day to reach/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Try a question" }));
  expect(onPractice).toHaveBeenCalledOnce();
  rerender(<PracticeTree growth={{ ...growth, days: 30, today: true }} onPractice={onPractice} />);
  expect(screen.getByText(/full bloom/)).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Try a question" })).toBeNull();
  expect(screen.queryByRole("progressbar")).toBeNull();
});

it("previews every stage without changing the earned stage and reopens at the current tree", () => {
  render(<PracticeTree growth={{ days: 1, streak: 1, best: 1, today: true }} onPractice={vi.fn()} />);
  const dialog = document.querySelector("dialog")!;
  dialog.showModal = () => dialog.setAttribute("open", "");
  dialog.close = () => dialog.removeAttribute("open");
  const open = screen.getByRole("button", { name: /Explore growth/ });
  fireEvent.click(open);
  expect(screen.getByRole("dialog")).toBeVisible();
  for (const name of ["Seed", "Sprout", "Seedling", "Small plant", "First flowers", "Young tree", "Blossoming tree"]) {
    const tile = screen.getByRole("button", { name: new RegExp("^" + name + " ") });
    fireEvent.click(tile);
    expect(tile).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("heading", { name })).toBeVisible();
    expect(screen.getByRole("button", { current: "step" })).toHaveTextContent("Sprout");
  }
  fireEvent.click(screen.getByRole("button", { name: "Close" }));
  expect(screen.queryByRole("dialog")).toBeNull();
  fireEvent.click(open);
  expect(screen.getByRole("heading", { name: "Sprout" })).toBeVisible();
});
