import Navbar from "../components/Navbar";
import Orb3D from "../components/Orb3D";

import { useState, useEffect } from "react";
import { useChat } from "../context/ChatContext";
import SpeechRecognition, {
  useSpeechRecognition,
} from "react-speech-recognition";
import { isVoiceEnabled, setVoiceEnabled, stopSpeaking } from "../utils/speak";

export default function VoicePage() {
  const [state, setState] = useState("idle");
  const [voiceOn, setVoiceOn] = useState(isVoiceEnabled());

  const { sendMessage } = useChat();

  const {
    transcript,
    listening,
    resetTranscript,
    browserSupportsSpeechRecognition,
  } = useSpeechRecognition();

 useEffect(() => {
  if (!browserSupportsSpeechRecognition) return;

  if (!listening && transcript.trim() !== "") {
    setState("thinking");

    sendMessage(transcript);

    resetTranscript();

    setTimeout(() => {
      setState("idle");
    }, 1000);
  }
}, [listening]);

// 👇 Add this here
useEffect(() => {
  if (listening) {
    stopSpeaking();
    setState("listening");
  }
}, [listening]);

function startListening() {
  stopSpeaking();

  resetTranscript();

  setState("listening");

  SpeechRecognition.startListening({
    continuous: false,
    language: "en-US",
  });
}

function toggleVoice() {
  const next = !voiceOn;
  setVoiceOn(next);
  setVoiceEnabled(next);
}

  return (
    <div className="voicePage">
      <Navbar />

      <h1 className="voiceTitle">JARVIS</h1>

      <div className="voiceStatusCard">
        <div>
          <p className="voiceStatusLabel">Voice Output</p>
          <h3 className="voiceStatusValue">
            {voiceOn ? "Enabled" : "Disabled"}
          </h3>
        </div>

        <button className={`voiceSwitch ${voiceOn ? "on" : "off"}`} onClick={toggleVoice}>
          <span className="voiceSwitchTrack">
            <span className="voiceSwitchThumb" />
          </span>
        </button>
      </div>

      <div
  className="orbContainer"
  onClick={startListening}
>
  <Orb3D state={state} />
</div>

     <h2 className="status">
  {state.toUpperCase()}
</h2>

<p className="voiceHint">
  Click the orb to start talking
</p>

      
    </div>
  );
}