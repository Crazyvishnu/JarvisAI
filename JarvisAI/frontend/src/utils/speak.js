import API from "../services/api";

let currentAudio = null;
const VOICE_KEY = "jarvis_voice_enabled";

export function isVoiceEnabled() {
  const value = window.localStorage.getItem(VOICE_KEY);
  return value === null ? true : value === "true";
}

export function setVoiceEnabled(enabled) {
  window.localStorage.setItem(VOICE_KEY, enabled ? "true" : "false");
}

function fallbackSpeak(text, onEnd) {
  window.speechSynthesis.cancel();

  const utter = new SpeechSynthesisUtterance(text);

  utter.rate = 1;
  utter.pitch = 1;
  utter.volume = 1;

  utter.onend = () => {
    if (onEnd) onEnd();
  };

  speechSynthesis.speak(utter);
}

export async function speak(text, onEnd) {
  if (!isVoiceEnabled()) {
    if (onEnd) onEnd();
    return;
  }

  stopSpeaking();

  try {
    const response = await API.post(
      "/voice/speak",
      { text },
      { responseType: "blob" }
    );

    const audioUrl = URL.createObjectURL(response.data);
    currentAudio = new Audio(audioUrl);

    currentAudio.onended = () => {
      URL.revokeObjectURL(audioUrl);
      currentAudio = null;

      if (onEnd) onEnd();
    };

    currentAudio.onerror = () => {
      URL.revokeObjectURL(audioUrl);
      currentAudio = null;
      fallbackSpeak(text, onEnd);
    };

    await currentAudio.play();
  } catch (error) {
    fallbackSpeak(text, onEnd);
  }
}

export function stopSpeaking() {
  window.speechSynthesis.cancel();

  if (currentAudio) {
    currentAudio.pause();
    currentAudio.currentTime = 0;
    currentAudio = null;
  }
}