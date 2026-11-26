type SpeechResult = {
  results: ArrayLike<ArrayLike<{ transcript: string }>>;
  resultIndex: number;
};

type SpeechRecognitionLike = {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((event: SpeechResult) => void) | null;
  onerror: ((event: { error?: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
};

type SpeechRecognitionConstructor = new () => SpeechRecognitionLike;
type SpeechWindow = Window & {
  SpeechRecognition?: SpeechRecognitionConstructor;
  webkitSpeechRecognition?: SpeechRecognitionConstructor;
};

export function speechInputSupported(): boolean {
  if (typeof window === "undefined") return false;
  const speechWindow = window as SpeechWindow;
  return Boolean(speechWindow.SpeechRecognition ?? speechWindow.webkitSpeechRecognition);
}

export function startSpeechInput(
  locale: "en" | "te",
  onTranscript: (transcript: string) => void,
  onError: () => void,
  onEnd: () => void,
): (() => void) | null {
  if (typeof window === "undefined") return null;
  const speechWindow = window as SpeechWindow;
  const Recognition = speechWindow.SpeechRecognition ?? speechWindow.webkitSpeechRecognition;
  if (!Recognition) return null;

  const recognition = new Recognition();
  recognition.lang = locale === "te" ? "te-IN" : "en-IN";
  recognition.interimResults = false;
  recognition.continuous = false;
  recognition.onresult = (event) => {
    const transcript = event.results[event.resultIndex]?.[0]?.transcript?.trim();
    if (transcript) onTranscript(transcript);
  };
  recognition.onerror = () => onError();
  recognition.onend = onEnd;
  try {
    recognition.start();
  } catch {
    onError();
    return null;
  }
  return () => recognition.stop();
}

export function speechOutputSupported(): boolean {
  if (typeof window === "undefined") return false;
  const speechWindow = window as Window & {
    speechSynthesis?: SpeechSynthesis;
    SpeechSynthesisUtterance?: typeof SpeechSynthesisUtterance;
  };
  return Boolean(speechWindow.speechSynthesis && speechWindow.SpeechSynthesisUtterance);
}

export function speakText(text: string, locale: "en" | "te"): boolean {
  if (!speechOutputSupported()) return false;
  const speechWindow = window as Window & {
    speechSynthesis: SpeechSynthesis;
    SpeechSynthesisUtterance: typeof SpeechSynthesisUtterance;
  };
  speechWindow.speechSynthesis.cancel();
  const utterance = new speechWindow.SpeechSynthesisUtterance(text);
  utterance.lang = locale === "te" ? "te-IN" : "en-IN";
  speechWindow.speechSynthesis.speak(utterance);
  return true;
}

export function stopSpeaking(): void {
  if (typeof window !== "undefined" && window.speechSynthesis) {
    window.speechSynthesis.cancel();
  }
}
