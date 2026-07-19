import { NavLink } from "react-router-dom";
import { ADMIN_SECTIONS } from "./sections";

/** Secondary nav for /admin/* — one item per admin function */
export default function AdminNav() {
  return (
    <nav className="admin-nav" aria-label="Admin sections">
      <NavLink
        to="/admin"
        end
        className={({ isActive }) =>
          `admin-nav__link${isActive ? " admin-nav__link--active" : ""}`
        }
      >
        Household
      </NavLink>
      {ADMIN_SECTIONS.map((section) => (
        <NavLink
          key={section.id}
          to={section.path}
          className={({ isActive }) =>
            `admin-nav__link${isActive ? " admin-nav__link--active" : ""}`
          }
        >
          {section.navLabel || section.label}
        </NavLink>
      ))}
    </nav>
  );
}
