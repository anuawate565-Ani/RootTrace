import { fireEvent, render, screen } from "@testing-library/react";
import { vi } from "vitest";
import { PracticeTree } from "../src/routes/student/PracticeTree";

it("offers practice until the day counts and keeps the tree after a gap", () => {
  const onPractice = vi.fn();
  const growth = { days: 6, streak: 0, best: 4, today: false };
  const { rerender } = render(<PracticeTree growth={growth} onPractice={onPractice} />);
  expect(screen.getByText(/1 more day to reach/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button"));
  expect(onPractice).toHaveBeenCalledOnce();
  rerender(<PracticeTree growth={{ ...growth, days: 30, today: true }} onPractice={onPractice} />);
  expect(screen.getByText(/full bloom/)).toBeInTheDocument();
  expect(screen.queryByRole("button")).toBeNull();
  expect(screen.queryByRole("progressbar")).toBeNull();
});
