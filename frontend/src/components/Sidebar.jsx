import { NavLink } from "react-router-dom";
import "./Sidebar.css";

import {
  FaTachometerAlt,
  FaUsers,
  FaClock,
  FaClipboardList,
  FaHistory,
  FaDesktop,
  FaMobileAlt,
  FaGlobe,
  FaChartLine,
  FaFileAlt,
  FaBell,
  FaUserFriends,
  FaCog,
  FaRocket,
  FaWaveSquare,
} from "react-icons/fa";

function Sidebar() {
  return (
    <aside className="sidebar">

      {/* ================= LOGO ================= */}

      <div className="logo">

        <div className="logo-icon">
          <FaWaveSquare />
        </div>

        <div className="logo-text">
          <h2>EMS</h2>
          <p>Employee Monitor</p>
        </div>

      </div>


      {/* ================= MENU ================= */}

      <div className="menu">

        <NavLink
          to="/"
          end
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <FaTachometerAlt />
          <span>Dashboard</span>
        </NavLink>


        <NavLink
          to="/employees"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <FaUsers />
          <span>Employees</span>
        </NavLink>


        <NavLink
          to="/attendance"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <FaClock />
          <span>Attendance</span>
        </NavLink>


        <NavLink
          to="/activity"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <FaClipboardList />
          <span>Activity Logs</span>
        </NavLink>


        <NavLink
          to="/timeline"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <FaHistory />
          <span>Timeline</span>
        </NavLink>


        <NavLink
          to="/screenshots"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <FaDesktop />
          <span>Screenshots</span>
        </NavLink>


        <NavLink
          to="/apps"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <FaMobileAlt />
          <span>Application Usage</span>
        </NavLink>


        <NavLink
          to="/websites"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <FaGlobe />
          <span>Website Usage</span>
        </NavLink>


        <NavLink
          to="/productivity"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <FaChartLine />
          <span>Productivity</span>
        </NavLink>


        <NavLink
          to="/reports"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <FaFileAlt />
          <span>Reports</span>
        </NavLink>


        <NavLink
          to="/alerts"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <FaBell />
          <span>Alerts</span>
        </NavLink>


        <NavLink
          to="/teams"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <FaUserFriends />
          <span>Teams</span>
        </NavLink>


        <NavLink
          to="/settings"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <FaCog />
          <span>Settings</span>
        </NavLink>

      </div>


      {/* ================= BOTTOM CARD ================= */}

      <div className="sidebar-bottom-card">

        <div className="rocket-icon">
          <FaRocket />
        </div>

        <div>
          <strong>Keep productivity</strong>
          <span>on track!</span>
        </div>

      </div>

    </aside>
  );
}

export default Sidebar;