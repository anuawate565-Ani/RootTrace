import { vi } from "vitest";
import {
  createVoiceSession,
  getVoiceLanguageNotice,
  hasDevanagariScript,
  mapVoiceErrorMessage,
} from "../src/lib/voice";

describe("Voice and Devanagari handling", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("detects Devanagari and mixed scripts accurately", () => {
    expect(hasDevanagariScript("8 is greater than 4")).toBe(false);
    expect(hasDevanagariScript("क्योंकि 8 बड़ा है 4 से")).toBe(true);
    expect(hasDevanagariScript("1/8 is बड़ा")).toBe(true);
  });

  it("warns transparently for Hindi and Marathi voice capture", () => {
    expect(getVoiceLanguageNotice("en")).toBeNull();
    expect(getVoiceLanguageNotice("hi")).toMatch(/Hindi.*English explanations only/i);
    expect(getVoiceLanguageNotice("mr")).toMatch(/Marathi.*English explanations only/i);
  });

  it("maps Web Speech error codes to helpful student messages", () => {
    expect(mapVoiceErrorMessage("network")).toMatch(/network error.*Typed explanation/i);
    expect(mapVoiceErrorMessage("not-allowed")).toMatch(/Microphone permission/i);
    expect(mapVoiceErrorMessage("audio-capture")).toMatch(/microphone/i);
    expect(mapVoiceErrorMessage("no-speech")).toMatch(/No speech/i);
    expect(mapVoiceErrorMessage("aborted")).toMatch(/stopped/i);
    expect(mapVoiceErrorMessage("weird-code")).toMatch(/weird-code/i);
  });

  it("propagates mocked recognition transcript and network error lifecycle", () => {
    class FakeSpeech {
      lang = "";
      interimResults = false;
      maxAlternatives = 1;
      onresult = null;
      onerror = null;
      onend = null;
      start() {}
      stop() {}
    }
    vi.stubGlobal("SpeechRecognition", FakeSpeech);

    const onText = vi.fn();
    const onErr = vi.fn();
    const onEnd = vi.fn();
    const sess = createVoiceSession("en", onText, onErr, onEnd);
    expect(sess).not.toBeNull();
    sess!.onresult?.({ results: [[{ transcript: "test transcript" }]] });
    expect(onText).toHaveBeenCalledWith("test transcript");
    sess!.onerror?.({ error: "network" });
    expect(onErr).toHaveBeenCalledWith(expect.stringMatching(/network error/i));
    sess!.onend?.();
    expect(onEnd).toHaveBeenCalled();
  });
});
