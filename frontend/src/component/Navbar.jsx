import { NavLink } from "react-router-dom";
import { Search, Globe2, ChartLine } from "lucide-react";
import "./Navbar.css";

function Navbar() {
  return (
    <nav className="navbar">
      <div className="navbar-container">
        <NavLink to="/" className="navbar-brand">
          <span className="brand-icon">
            <Globe2 size={22} />
          </span>
          <span>
            Reuters<span className="brand-highlight">Search</span>
          </span>
        </NavLink>

        <div className="navbar-links">
          <NavLink
            to="/"
            end
            className={({ isActive }) =>
              `navbar-link ${isActive ? "active" : ""}`
            }
          >
            <Search size={18} />
            <span>Search</span>
          </NavLink>

          <NavLink
            to="/georeferences"
            className={({ isActive }) =>
              `navbar-link ${isActive ? "active" : ""}`
            }
          >
            <Globe2 size={18} />
            <span>Georeferences</span>
          </NavLink>

          <NavLink
            to="/timeline"
            className={({ isActive }) =>
              `navbar-link ${isActive ? "active" : ""}`
            }
          >
            <ChartLine size={18} />
            <span>Documents over Time</span>
          </NavLink>
        </div>
      </div>
    </nav>
  );
}

export default Navbar;
