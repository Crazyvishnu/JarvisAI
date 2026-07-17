import { NavLink } from "react-router-dom";

export default function Navbar() {
  return (
    <div className="navbar">
      <NavLink to="/" end className={({ isActive }) => (isActive ? "navLink active" : "navLink")}>
        Chat
      </NavLink>

      <NavLink to="/voice" className={({ isActive }) => (isActive ? "navLink active" : "navLink")}>
        Voice
      </NavLink>

      <NavLink to="/settings" className={({ isActive }) => (isActive ? "navLink active" : "navLink")}>
        Settings
      </NavLink>
    </div>
  );
}