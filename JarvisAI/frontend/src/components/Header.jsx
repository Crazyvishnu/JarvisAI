import { FaCog } from "react-icons/fa";

export default function Header() {
  return (
    <div className="header">
      <div className="headerTitleGroup">
        <p className="eyebrow">Dispatch Console · Local Tools · Voice Ready</p>
        <h1>JARVIS</h1>
      </div>

      <div className="headerStatus">
        <span className="statusLamp" />
        <span className="statusLabel">Online</span>
        <FaCog size={18} className="headerIcon" />
      </div>
    </div>
  );
}