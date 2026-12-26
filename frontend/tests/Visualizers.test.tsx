import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { I18nProvider, useI18n } from "../src/lib/i18n";
import { AlgebraVisualizer } from "../src/visualizers/AlgebraVisualizer";
import { IntegersVisualizer } from "../src/visualizers/IntegersVisualizer";
import { RatiosPercentagesVisualizer } from "../src/visualizers/RatiosPercentagesVisualizer";

function I18nProbe() {
  const { language, setLanguage, t } = useI18n();
  return (
    <div>
      <span data-testid="lang">{language}</span>
      <span data-testid="tagline">{t("tagline")}</span>
      <button onClick={() => setLanguage("hi")}>HI</button>
      <button onClick={() => setLanguage("mr")}>MR</button>
    </div>
  );
}

describe("Visualizers and localization", () => {
  it("supports stepping through equation balance solving", () => {
    render(<AlgebraVisualizer />);
    expect(screen.getByText("2x + 3 = 11")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Subtract 3 from both sides/i }));
    expect(screen.getByText(/2x = 8/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Divide both sides by 2/i }));
    expect(screen.getByText(/x = 4/)).toBeInTheDocument();
  });

  it("updates integer jump readout dynamically", () => {
    render(<IntegersVisualizer />);
    expect(screen.getByText(/-3 \+ 5 = 2/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Reset/i }));
    expect(screen.getByText(/Distance of result from zero: \|2\| = 2/)).toBeInTheDocument();
  });

  it("updates scaled ratio bar readout", () => {
    render(<RatiosPercentagesVisualizer />);
    expect(screen.getByText(/Ratio 3:5 = 3:5 \(Total: 8\)/)).toBeInTheDocument();
  });

  it("switches UI translations between English, Hindi, and Marathi", () => {
    render(
      <MemoryRouter>
        <I18nProvider>
          <I18nProbe />
        </I18nProvider>
      </MemoryRouter>
    );
    expect(screen.getByTestId("tagline")).toHaveTextContent("Find the thinking behind the answer.");
    fireEvent.click(screen.getByRole("button", { name: "HI" }));
    expect(screen.getByTestId("tagline")).toHaveTextContent("उत्तर के पीछे की सोच खोजें।");
    fireEvent.click(screen.getByRole("button", { name: "MR" }));
    expect(screen.getByTestId("tagline")).toHaveTextContent("उत्तरामागचा विचार शोधा.");
  });
});
