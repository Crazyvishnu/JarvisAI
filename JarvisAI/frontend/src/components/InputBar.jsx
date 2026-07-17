import { useState, useEffect } from "react";
import { FaPaperPlane, FaMicrophone } from "react-icons/fa";
import { useChat } from "../context/ChatContext";
import { stopSpeaking } from "../utils/speak";
import SpeechRecognition, {
  useSpeechRecognition,
} from "react-speech-recognition";

export default function InputBar() {
  const [text, setText] = useState("");
  const { sendMessage } = useChat();

  const {
    transcript,
    listening,
    resetTranscript,
    browserSupportsSpeechRecognition,
  } = useSpeechRecognition();

  useEffect(() => {
    setText(transcript);
  }, [transcript]);

  // Auto-send when speech ends
  useEffect(() => {
    if (!listening && transcript.trim() !== "") {
      sendMessage(transcript);
      setText("");
      resetTranscript();
    }
  }, [listening]);

  function send() {
    if (!text.trim()) return;
    stopSpeaking();
    SpeechRecognition.stopListening();

    sendMessage(text);

    setText("");
    resetTranscript();
  }

  if (!browserSupportsSpeechRecognition) {
    return <div>Your browser doesn't support Speech Recognition.</div>;
  }

  return (
    <div className="inputBar">

      <input
        value={text}
        placeholder="Send a command..."
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter") send();
        }}
      />

      <button
       onClick={() => {

    // Stop JARVIS if it's talking
    stopSpeaking();

    if (listening) {
        SpeechRecognition.stopListening();
    } else {
        resetTranscript();
        SpeechRecognition.startListening({
            continuous: false,
            language: "en-US",
        });
    }
}}
      >
        <FaMicrophone className={listening ? "inputIcon listening" : "inputIcon"} />
      </button>

      <button onClick={send}>
        <FaPaperPlane className="inputIcon" />
      </button>

      {listening && (
        <div
          style={{
            color: "#d9a54b",
            marginLeft: "10px",
            alignSelf: "center",
            fontFamily: "var(--font-mono)",
            fontSize: "13px",
            letterSpacing: "0.06em",
          }}
        >
          ● Listening...
        </div>
      )}

    </div>
  );
}