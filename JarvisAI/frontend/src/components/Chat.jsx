import { useChat } from "../context/ChatContext";
import ReactMarkdown from "react-markdown";

// Maps a backend "provider" name to a short dispatch-console channel code
// and a tone (used for both the dot and the code chip color). Anything not
// listed here still gets a sensible fallback rather than being hidden.
const CHANNELS = {
  NVIDIA: { code: "AI", tone: "brass" },
  Ollama: { code: "AI", tone: "brass" },
  "Browser Agent": { code: "NET", tone: "wire" },
  Planner: { code: "NET", tone: "wire" },
  Files: { code: "FS", tone: "verdigris" },
  Mail: { code: "MAIL", tone: "wire" },
  Calendar: { code: "CAL", tone: "verdigris" },
  Telegram: { code: "TG", tone: "wire" },
  Terminal: { code: "SYS", tone: "rust" },
  Calculator: { code: "CALC", tone: "muted" },
  Memory: { code: "MEM", tone: "brass" },
  Time: { code: "CLK", tone: "muted" },
  Apps: { code: "APP", tone: "muted" },
};

function channelFor(provider) {
  if (!provider) return null;
  return CHANNELS[provider] || { code: "SYS", tone: "muted" };
}

export default function Chat() {
  const { messages, loading } = useChat();

  let replyCount = 0;

  return (
    <div className="chatWindow">
      {messages.map((msg, index) => {
        const isAssistant = msg.role === "assistant";

        if (isAssistant) {
          replyCount += 1;
        }

        const channel = isAssistant ? channelFor(msg.provider) : null;

        return (
          <div key={index} className={msg.role}>
            {msg.role === "user" && <div className="msgMeta">You</div>}

            {channel && (
              <div className="channelChip">
                <span className={`historyDot tone-${channel.tone}`} />
                <span className="channelNum">{String(replyCount).padStart(3, "0")}</span>
                <span className={`channelCode tone-${channel.tone}`}>{channel.code}</span>
                <span className="channelName">{msg.provider}</span>
              </div>
            )}

            <ReactMarkdown>{msg.content}</ReactMarkdown>
          </div>
        );
      })}

      {loading && (
        <div className="assistant">
          <div className="channelChip">
            <span className="historyDot tone-muted pulseDot" />
            <span className="channelCode tone-muted">…</span>
            <span className="channelName">routing</span>
          </div>

          Routing your request…
        </div>
      )}
    </div>
  );
}