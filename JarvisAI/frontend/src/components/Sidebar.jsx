import { FaRobot, FaPlus } from "react-icons/fa";
import { useChat } from "../context/ChatContext";

// Placeholder log entries — swap for real session history once that's
// wired up. `tone` just picks which channel dot color to show.
const LOG = [
  { title: "Hello Jarvis", tone: "brass" },
  { title: "Weather", tone: "wire" },
  { title: "Coding Help", tone: "verdigris" },
];

export default function Sidebar() {
  const { startNewChat } = useChat();

  return (
    <div className="sidebar">
      <h2>JARVIS</h2>

      <button className="newChat" onClick={startNewChat}>
        <FaPlus />
        New Session
      </button>

      <div className="history">
        {LOG.map((item, index) => (
          <div key={item.title} className="historyItem">
            <span className={`historyDot tone-${item.tone}`} />
            <span className="historyIndex">{String(index + 1).padStart(3, "0")}</span>
            <span className="historyTitle">{item.title}</span>
          </div>
        ))}
      </div>

      <div className="bottom">
        <FaRobot size={24} />
        <p>Personal Agent</p>
      </div>
    </div>
  );
}