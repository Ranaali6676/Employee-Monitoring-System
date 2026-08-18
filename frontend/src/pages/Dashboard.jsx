import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import DashboardCard from "../components/DashboardCard";
import "./Dashboard.css";

import {
  FaUsers,
  FaUserCheck,
  FaUserTimes,
} from "react-icons/fa";

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

const API_URL = "http://52.34.186.101:8000";

function Dashboard() {
  const navigate = useNavigate();

  const [stats, setStats] = useState(null);

  const [selectedDate, setSelectedDate] = useState(
    new Date().toISOString().split("T")[0]
  );

  const [employees, setEmployees] = useState([]);
  const [activityStatus, setActivityStatus] = useState([]);

  /* ================= HEADER STATES ================= */

  const [employeeSearch, setEmployeeSearch] = useState("");

  const [showNotifications, setShowNotifications] =
    useState(false);

  const [showProfile, setShowProfile] =
    useState(false);

  /* ================= FETCH DATA ================= */

  useEffect(() => {
    Promise.all([
      fetch(
        `${API_URL}/dashboard/stats?selected_date=${selectedDate}`
      ).then((res) => res.json()),

      fetch(
        `${API_URL}/employees/`
      ).then((res) => res.json()),

      fetch(
        `${API_URL}/activity-status/?selected_date=${selectedDate}`
      ).then((res) => res.json()),
    ])
      .then(
        ([
          statsData,
          employeesData,
          activityData,
        ]) => {
          setStats(statsData);
          setEmployees(employeesData);
          setActivityStatus(activityData);
        }
      )
      .catch(console.error);
  }, [selectedDate]);

  /* ================= LOADING ================= */

  if (!stats) {
    return (
      <div className="dashboard">
        <h2>Loading Dashboard...</h2>
      </div>
    );
  }

  /* ================= SEARCH ================= */

  const filteredEmployees = employees.filter((emp) =>
    emp.name
      ?.toLowerCase()
      .includes(employeeSearch.toLowerCase())
  );

  /* ================= CHART DATA ================= */

  const productivityData = [
    {
      day: "Employees",
      value: stats.total_employees,
    },
    {
      day: "Online",
      value: stats.online_employees,
    },
    {
      day: "Offline",
      value: stats.offline_employees,
    },
    {
      day: "Screenshots",
      value: stats.screenshots_today,
    },
    {
      day: "Activity",
      value: stats.activity_today,
    },
    {
      day: "Apps",
      value: stats.apps_today,
    },
    {
      day: "Websites",
      value: stats.websites_today,
    },
  ];

  /* ================= UI ================= */

  return (
    <div className="dashboard">

      {/* ========================================
          HEADER
      ======================================== */}

      <div className="dashboard-header">

        <div className="dashboard-welcome">

          <h1>
            Welcome back, Admin! <span>👋</span>
          </h1>

          <p>
            Here's what's happening with your team today.
          </p>

        </div>

        <div className="dashboard-header-actions">

          {/* SEARCH */}

          <div className="employee-search">

            <input
              type="text"
              placeholder="Search employees..."
              value={employeeSearch}
              onChange={(e) =>
                setEmployeeSearch(e.target.value)
              }
            />

            <span>⌕</span>

          </div>

          {/* NOTIFICATION */}

          <div
            className="notification"
            onClick={() => {
              setShowNotifications(
                !showNotifications
              );

              setShowProfile(false);
            }}
          >

            🔔

            <span className="notification-badge">
              3
            </span>

            {showNotifications && (

              <div
                className="notification-dropdown"
                onClick={(e) =>
                  e.stopPropagation()
                }
              >

                <h4>
                  Notifications
                </h4>

                <div className="notification-item">
                  🟢 Sara Khan is online
                </div>

                <div className="notification-item">
                  🟡 Ali Khan is idle
                </div>

                <div className="notification-item">
                  📸 New screenshots available
                </div>

              </div>

            )}

          </div>

          {/* ADMIN PROFILE */}

          <div
            className="admin-profile"
            onClick={() => {

              setShowProfile(
                !showProfile
              );

              setShowNotifications(false);

            }}
          >

            <div className="admin-avatar">
              AD
            </div>

            <div>

              <strong>
                Admin User
              </strong>

              <small>
                Administrator
              </small>

            </div>

            <span className="profile-arrow">
              ⌄
            </span>

            {/* PROFILE DROPDOWN */}

            {showProfile && (

              <div
                className="profile-dropdown"
                onClick={(e) =>
                  e.stopPropagation()
                }
              >

                <div className="profile-dropdown-header">

                  <strong>
                    Admin User
                  </strong>

                  <small>
                    Administrator
                  </small>

                </div>

                <button>
                  Profile
                </button>

                <button>
                  Settings
                </button>

                {/* REAL LOGOUT */}

                <button
                  onClick={() => {

                    localStorage.removeItem(
                      "access_token"
                    );

                    localStorage.removeItem(
                      "admin"
                    );

                    navigate("/login");

                  }}
                >
                  Logout
                </button>

              </div>

            )}

          </div>

        </div>

      </div>

      {/* ========================================
          TOOLBAR
      ======================================== */}

      <div className="dashboard-toolbar">

        <input
          type="date"
          value={selectedDate}
          onChange={(e) =>
            setSelectedDate(e.target.value)
          }
        />

        <button
          onClick={() => {
            window.location.href =
              `${API_URL}/reports/export/pdf?selected_date=${selectedDate}`;
          }}
        >
          Generate Report
        </button>

      </div>

      {/* ========================================
          DASHBOARD GRID
      ======================================== */}

      <div className="dashboard-grid">

        {/* ========================================
            KPI CARDS
        ======================================== */}

        <div className="dashboard-cards">

          {/* TOTAL EMPLOYEES */}

          <DashboardCard
            title="Total Employees"
            value={stats.total_employees}
            icon={<FaUsers />}
            color="#2563EB"
          />

          {/* ONLINE EMPLOYEES */}

          <DashboardCard
            title="Online Employees"
            value={stats.online_employees}
            icon={<FaUserCheck />}
            color="#10B981"
          />

          {/* OFFLINE EMPLOYEES */}

          <DashboardCard
            title="Offline Employees"
            value={stats.offline_employees}
            icon={<FaUserTimes />}
            color="#EF4444"
          />

        </div>

        {/* ========================================
            SYSTEM OVERVIEW
        ======================================== */}

        <div className="chart-box">

          <h2>
            System Overview
          </h2>

          <ResponsiveContainer
            width="100%"
            height={350}
          >

            <LineChart
              data={productivityData}
            >

              <XAxis
                dataKey="day"
              />

              <YAxis />

              <Tooltip />

              <Line
                type="monotone"
                dataKey="value"
                stroke="#673DE6"
                strokeWidth={3}
                dot={{
                  r: 4,
                }}
              />

            </LineChart>

          </ResponsiveContainer>

        </div>

        {/* ========================================
            LIVE EMPLOYEE STATUS
        ======================================== */}

        <div className="table-box">

          <h2>
            Live Employee Status
          </h2>

          <table>

            <thead>

              <tr>

                <th>
                  Employee
                </th>

                <th>
                  Status
                </th>

                <th>
                  Total Idle Time
                </th>

              </tr>

            </thead>

            <tbody>

              {activityStatus.length > 0 ? (

                activityStatus.map(
                  (item, index) => (

                    <tr key={index}>

                      <td>
                        {item.employee_name}
                      </td>

                      <td>

                        {item.status === "Active"
                          ? "🟢 Active"
                          : item.status === "Idle"
                          ? "🟡 Idle"
                          : "🔴 Offline"}

                      </td>

                      <td>

                        {item.daily_idle_seconds || 0} sec

                      </td>

                    </tr>

                  )
                )

              ) : (

                <tr>

                  <td colSpan="3">
                    No Activity Data
                  </td>

                </tr>

              )}

            </tbody>

          </table>

        </div>

        {/* ========================================
            EMPLOYEES OVERVIEW
        ======================================== */}

        <div className="table-box">

          <h2>
            Employees Overview
          </h2>

          <table>

            <thead>

              <tr>

                <th>
                  Name
                </th>

                <th>
                  Department
                </th>

                <th>
                  Status
                </th>

              </tr>

            </thead>

            <tbody>

              {filteredEmployees.length > 0 ? (

                filteredEmployees.map(
                  (emp) => (

                    <tr key={emp.id}>

                      <td>
                        {emp.name}
                      </td>

                      <td>
                        {emp.department}
                      </td>

                      <td>

                        {emp.status === "Online"
                          ? "🟢 Online"
                          : "🔴 Offline"}

                      </td>

                    </tr>

                  )
                )

              ) : (

                <tr>

                  <td colSpan="3">

                    {employeeSearch
                      ? "No employees found"
                      : "No Employees"}

                  </td>

                </tr>

              )}

            </tbody>

          </table>

        </div>

      </div>

    </div>
  );
}

export default Dashboard;