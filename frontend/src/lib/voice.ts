export interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  start: () => void;
  stop: () => void;
  abort?: () => void;
  onresult: ((ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((ev: { error: string }) => void) | null;
  onend: (() => void) | null;
}

type SpeechCtor = new () => SpeechRecognitionLike;

function getSpeechConstructor(): SpeechCtor | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as {
    SpeechRecognition?: SpeechCtor;
    webkitSpeechRecognition?: SpeechCtor;
  };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

export function isVoiceSupported(): boolean {
  return getSpeechConstructor() !== null;
}

export function isVoiceSecureContext(): boolean {
  if (typeof window === "undefined") return false;
  return Boolean(window.isSecureContext);
}

export function hasDevanagariScript(text: string): boolean {
  return /[\u0900-\u097f]/.test(text);
}

export function getVoiceLanguageNotice(lang: "en" | "hi" | "mr"): string | null {
  if (lang === "en") return null;
  const label = lang === "hi" ? "Hindi" : "Marathi";
  return `${label} voice capture preserves Devanagari text in the box, but RootTrace's rule-based diagnosis currently analyses English explanations only. Type or translate your reasoning in English to receive evidence-based feedback.`;
}

export function mapVoiceErrorMessage(errorCode: string): string {
  switch (errorCode) {
    case "network":
      return "Voice recognition could not reach the browser's speech service (network error). Typed explanation input still works below.";
    case "not-allowed":
    case "service-not-allowed":
      return "Microphone permission was blocked. Allow microphone access in your browser settings, or type your explanation below.";
    case "audio-capture":
      return "No working microphone was detected. Please type your explanation below.";
    case "no-speech":
      return "No speech was heard. Try speaking again or type your explanation below.";
    case "aborted":
      return "Voice capture stopped before finishing. You can try again or type your explanation below.";
    case "language-not-supported":
      return "The selected voice language is not supported by this browser. Please type your explanation below.";
    default:
      return `Voice capture unavailable (${errorCode || "unknown"}). Typed explanation input still works below.`;
  }
}

export function createVoiceSession(
  lang: "en" | "hi" | "mr",
  onTranscript: (text: string) => void,
  onError: (msg: string) => void,
  onEnd: () => void
): SpeechRecognitionLike | null {
  const Ctor = getSpeechConstructor();
  if (!Ctor) return null;
  const rec = new Ctor();
  rec.lang = lang === "hi" ? "hi-IN" : lang === "mr" ? "mr-IN" : "en-IN";
  rec.interimResults = false;
  rec.maxAlternatives = 1;
  rec.onresult = (ev) => {
    const first = ev.results?.[0]?.[0]?.transcript;
    if (first) onTranscript(first);
  };
  rec.onerror = (ev) => {
    onError(mapVoiceErrorMessage(ev.error));
  };
  rec.onend = onEnd;
  return rec;
}
