
import React, { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import {
  FaArrowLeft,
  FaUser,
  FaEnvelope,
  FaBuilding,
  FaBriefcase,
  FaCircle,
  FaChartLine,
  FaDesktop,
  FaGlobe,
  FaClock,
  FaKeyboard,
  FaMouse,
  FaCheckCircle,
  FaPauseCircle,
  FaWindowMaximize
} from "react-icons/fa";

import "../styles/DashboardPages.css";

const API_URL = "http://52.34.186.101:8000";


// ============================================================
// FORMAT TIME
// ============================================================

function formatTime(seconds) {

  const value = Number(seconds) || 0;

  if (value <= 0) {
    return "0 sec";
  }

  const hours = Math.floor(value / 3600);

  const minutes = Math.floor(
    (value % 3600) / 60
  );

  const remainingSeconds = Math.floor(
    value % 60
  );


  if (hours > 0) {

    return `${hours}h ${minutes}m`;

  }


  if (minutes > 0) {

    return `${minutes}m ${remainingSeconds}s`;

  }


  return `${remainingSeconds}s`;

}


// ============================================================
// FORMAT NUMBER
// ============================================================

function formatNumber(value) {

  return Number(value || 0).toLocaleString();

}


// ============================================================
// EMPLOYEE DETAILS
// ============================================================

function EmployeeDetails() {

  const { id: employeeId } = useParams();

  const navigate = useNavigate();


  // ==========================================================
  // STATE
  // ==========================================================

  const [employee, setEmployee] =
    useState(null);

  const [selectedDate, setSelectedDate] =
    useState(
      new Date()
        .toISOString()
        .split("T")[0]
    );

  const [lastUpdated, setLastUpdated] =
    useState(null);

  const [loading, setLoading] =
    useState(true);

  const [error, setError] =
    useState("");


  // ==========================================================
  // FETCH EMPLOYEE DETAILS
  // ==========================================================

  const fetchEmployeeDetails =
    useCallback(async () => {

      try {

        const response =
          await fetch(
            `${API_URL}/productivity/employee/${employeeId}?selected_date=${selectedDate}`
          );


        if (!response.ok) {

          throw new Error(
            `Failed to load employee data (${response.status})`
          );

        }


        const result =
          await response.json();


        console.log(
          "Employee Details API:",
          result
        );


        setEmployee(result);

        setLastUpdated(
          new Date()
        );

        setError("");

      }

      catch (err) {

        console.error(
          "Employee Details Error:",
          err
        );

        setError(
          err.message ||
          "Failed to load employee details."
        );

      }

      finally {

        setLoading(false);

      }

    }, [employeeId, selectedDate]);


  // ==========================================================
  // INITIAL LOAD + DATE CHANGE + REAL TIME
  // ==========================================================

  useEffect(() => {

    setLoading(true);

    fetchEmployeeDetails();


    const interval =
      setInterval(() => {

        fetchEmployeeDetails();

      }, 30000);


    return () => {

      clearInterval(interval);

    };

  }, [fetchEmployeeDetails]);


  // ==========================================================
  // LOADING
  // ==========================================================

  if (loading && !employee) {

    return (

      <div className="page-container">

        <div className="page-header">

          <div>

            <h1>
              Employee Details
            </h1>

            <p>
              Loading employee information...
            </p>

          </div>

        </div>

      </div>

    );

  }


  // ==========================================================
  // ERROR
  // ==========================================================

  if (error && !employee) {

    return (

      <div className="page-container">

        <div className="page-header">

          <div>

            <h1>
              Employee Details
            </h1>

            <p>
              {error}
            </p>

          </div>

<button onClick={() => navigate("/employees") } className="add-btn" style={{ background: "#6C5CE7", 
  color: "#fff", border: "none", padding: "8px 14px", borderRadius: "6px", cursor: "pointer" }} > <FaArrowLeft /> {" "}Back to Employees </button>

        </div>

      </div>

    );

  }


  if (!employee) {
    return null;
  }


  // ==========================================================
  // DATA
  // ==========================================================

  const applications =
    employee.applications || [];


  const websites =
    employee.websites || [];


  const productivity =
    Number(
      employee.productivity || 0
    );


  const timeScore =
    Number(
      employee.time_score || 0
    );


  const currentStatus =
    employee.current_status ||
    "Offline";


  // ==========================================================
  // STATUS CLASS
  // ==========================================================

  const statusClass =
    currentStatus === "Active"
      ? "status-active"
      : currentStatus === "Idle"
        ? "status-idle"
        : "status-offline";


  return (

    <div className="page-container">


      {/* ==================================================== */}
      {/* HEADER */}
      {/* ==================================================== */}

      <div
        className="page-header"
        style={{
          alignItems: "center"
        }}
      >


        <div>

<button
  onClick={() =>
    navigate("/employees")
  }
  className="back-employees-btn"
>
  <FaArrowLeft />
  Back to Employees
</button>

          <h1>
            {employee.employee_name}
          </h1>


          <p>
            Employee productivity and activity details
          </p>


          <p
            style={{
              fontSize: "12px",
              marginTop: "6px"
            }}
          >

            🟢 Live Updating

            {lastUpdated &&
              ` | Updated: ${lastUpdated.toLocaleTimeString()}`
            }

          </p>

        </div>


        {/* DATE FILTER */}

        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "8px"
          }}
        >

          <label
            style={{
              fontSize: "13px",
              fontWeight: "600"
            }}
          >
            Select Date:
          </label>


          <input
            type="date"
            value={selectedDate}

            onChange={(e) =>
              setSelectedDate(
                e.target.value
              )
            }

            style={{
              padding: "8px 10px",
              borderRadius: "6px",
              border: "1px solid #ccc"
            }}
          />

        </div>

      </div>


      {/* ==================================================== */}
      {/* EMPLOYEE INFORMATION */}
      {/* ==================================================== */}

      <div
        className="dashboard-cards"
        style={{
          marginBottom: "20px"
        }}
      >


        {/* NAME */}

        <div className="dashboard-card">

          <FaUser />

          <div>

            <h3>
              Employee
            </h3>

            <h2
              style={{
                fontSize: "18px"
              }}
            >
              {employee.employee_name}
            </h2>

          </div>

        </div>


        {/* EMAIL */}

        <div className="dashboard-card">

          <FaEnvelope />

          <div>

            <h3>
              Email
            </h3>

            <h2
              style={{
                fontSize: "16px"
              }}
            >
              {employee.email || "-"}
            </h2>

          </div>

        </div>


        {/* DEPARTMENT */}

        <div className="dashboard-card">

          <FaBuilding />

          <div>

            <h3>
              Department
            </h3>

            <h2
              style={{
                fontSize: "18px"
              }}
            >
              {employee.department || "-"}
            </h2>

          </div>

        </div>


        {/* DESIGNATION */}

        <div className="dashboard-card">

          <FaBriefcase />

          <div>

            <h3>
              Designation
            </h3>

            <h2
              style={{
                fontSize: "18px"
              }}
            >
              {employee.designation || "-"}
            </h2>

          </div>

        </div>


        {/* STATUS */}

        <div className="dashboard-card">

          <FaCircle />

          <div>

            <h3>
              Current Status
            </h3>

            <h2
              className={statusClass}
              style={{
                fontSize: "18px"
              }}
            >
              {currentStatus}
            </h2>

          </div>

        </div>


      </div>


      {/* ==================================================== */}
      {/* PRODUCTIVITY CARDS */}
      {/* ==================================================== */}

      <div className="dashboard-cards">


        {/* PRODUCTIVITY */}

        <div className="dashboard-card">

          <FaChartLine />

          <div>

            <h3>
              Productivity
            </h3>

            <h2>
              {productivity}%
            </h2>

          </div>

        </div>


        {/* TIME SCORE */}

        <div className="dashboard-card">

          <FaClock />

          <div>

            <h3>
              Time Score
            </h3>

            <h2>
              {timeScore}%
            </h2>

          </div>

        </div>


        {/* APP TIME */}

        <div className="dashboard-card">

          <FaDesktop />

          <div>

            <h3>
              App Time
            </h3>

            <h2>
              {formatTime(
                employee.app_time_seconds
              )}
            </h2>

          </div>

        </div>


        {/* WEBSITE TIME */}

        <div className="dashboard-card">

          <FaGlobe />

          <div>

            <h3>
              Website Time
            </h3>

            <h2>
              {formatTime(
                employee.website_time_seconds
              )}
            </h2>

          </div>

        </div>


        {/* IDLE TIME */}

        <div className="dashboard-card">

          <FaPauseCircle />

          <div>

            <h3>
              Idle Time
            </h3>

            <h2>
              {formatTime(
                employee.idle_seconds
              )}
            </h2>

          </div>

        </div>


        {/* ACTIVE LOGS */}

        <div className="dashboard-card">

          <FaCheckCircle />

          <div>

            <h3>
              Active Logs
            </h3>

            <h2>
              {employee.active_logs || 0}
            </h2>

          </div>

        </div>


        {/* IDLE LOGS */}

        <div className="dashboard-card">

          <FaPauseCircle />

          <div>

            <h3>
              Idle Logs
            </h3>

            <h2>
              {employee.idle_logs || 0}
            </h2>

          </div>

        </div>


        {/* KEYSTROKES */}

        <div className="dashboard-card">

          <FaKeyboard />

          <div>

            <h3>
              Keystrokes
            </h3>

            <h2>
              {formatNumber(
                employee.keystrokes
              )}
            </h2>

          </div>

        </div>


        {/* MOUSE */}

        <div className="dashboard-card">

          <FaMouse />

          <div>

            <h3>
              Mouse Events
            </h3>

            <h2>
              {formatNumber(
                employee.mouse_events
              )}
            </h2>

          </div>

        </div>


      </div>


      {/* ==================================================== */}
      {/* PRODUCTIVITY BREAKDOWN */}
      {/* ==================================================== */}

      <div
        className="dashboard-cards"
        style={{
          marginTop: "20px"
        }}
      >


        {/* PRODUCTIVE */}

        <div className="dashboard-card">

          <FaChartLine />

          <div>

            <h3>
              Productive Time
            </h3>

            <h2>
              {formatTime(
                employee.productive_seconds
              )}
            </h2>

          </div>

        </div>


        {/* NON PRODUCTIVE */}

        <div className="dashboard-card">

          <FaWindowMaximize />

          <div>

            <h3>
              Non-Productive Time
            </h3>

            <h2>
              {formatTime(
                employee.non_productive_seconds
              )}
            </h2>

          </div>

        </div>


        {/* NEUTRAL */}

        <div className="dashboard-card">

          <FaGlobe />

          <div>

            <h3>
              Neutral Time
            </h3>

            <h2>
              {formatTime(
                employee.neutral_seconds
              )}
            </h2>

          </div>

        </div>


      </div>


      {/* ==================================================== */}
      {/* PRODUCTIVITY BAR */}
      {/* ==================================================== */}

      <div
        className="table-box"
        style={{
          marginTop: "20px"
        }}
      >

        <h2>
          Productivity Score
        </h2>


        <div
          style={{
            width: "100%",
            height: "14px",
            background: "#e5e7eb",
            borderRadius: "10px",
            overflow: "hidden",
            marginTop: "15px"
          }}
        >

          <div
            style={{
              width: `${Math.min(
                productivity,
                100
              )}%`,
              height: "100%",
              background: "#22c55e",
              borderRadius: "10px",
              transition:
                "width 0.4s ease"
            }}
          />

        </div>


        <div
          style={{
            marginTop: "8px",
            fontWeight: "600"
          }}
        >

          {productivity}% Productivity

        </div>

      </div>


      {/* ==================================================== */}
      {/* APPLICATIONS */}
      {/* ==================================================== */}

      <div
        className="table-box"
        style={{
          marginTop: "20px"
        }}
      >

        <h2>
          Application Usage
        </h2>


        {applications.length > 0 ? (

          <table>

            <thead>

              <tr>

                <th>
                  Application
                </th>

                <th>
                  Duration
                </th>

                <th>
                  Category
                </th>

              </tr>

            </thead>


            <tbody>

              {applications.map(
                (app, index) => (

                  <tr
                    key={`${app.application}-${index}`}
                  >

                    <td>

                      <div
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: "8px"
                        }}
                      >

                        <FaDesktop />

                        {app.application ||
                          "Unknown"}

                      </div>

                    </td>


                    <td>
                      {formatTime(
                        app.duration
                      )}
                    </td>


                    <td>

                      <span
                        className={
                          app.category ===
                          "Productive"
                            ? "status-active"
                            : app.category ===
                              "Non Productive"
                              ? "status-offline"
                              : "status-idle"
                        }
                      >

                        {app.category ||
                          "Neutral"}

                      </span>

                    </td>

                  </tr>

                )
              )}

            </tbody>

          </table>

        ) : (

          <p
            style={{
              marginTop: "15px"
            }}
          >
            No application usage for this date.
          </p>

        )}

      </div>


      {/* ==================================================== */}
      {/* WEBSITES */}
      {/* ==================================================== */}

      <div
        className="table-box"
        style={{
          marginTop: "20px"
        }}
      >

        <h2>
          Website Usage
        </h2>


        {websites.length > 0 ? (

          <table>

            <thead>

              <tr>

                <th>
                  Website
                </th>

                <th>
                  Duration
                </th>

                <th>
                  Category
                </th>

              </tr>

            </thead>


            <tbody>

              {websites.map(
                (website, index) => (

                  <tr
                    key={`${website.website}-${index}`}
                  >

                    <td>

                      <div
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: "8px"
                        }}
                      >

                        <FaGlobe />

                        {website.website ||
                          "Unknown"}

                      </div>

                    </td>


                    <td>
                      {formatTime(
                        website.duration
                      )}
                    </td>


                    <td>

                      <span
                        className={
                          website.category ===
                          "Productive"
                            ? "status-active"
                            : website.category ===
                              "Non Productive"
                              ? "status-offline"
                              : "status-idle"
                        }
                      >

                        {website.category ||
                          "Neutral"}

                      </span>

                    </td>

                  </tr>

                )
              )}

            </tbody>

          </table>

        ) : (

          <p
            style={{
              marginTop: "15px"
            }}
          >
            No website usage for this date.
          </p>

        )}

      </div>


      {/* ==================================================== */}
      {/* DATE INFORMATION */}
      {/* ==================================================== */}

      <div
        style={{
          textAlign: "center",
          marginTop: "25px",
          marginBottom: "20px",
          fontSize: "13px",
          color: "#666"
        }}
      >

        Showing productivity data for:

        <strong>
          {" "}{selectedDate}
        </strong>


        {loading && (

          <span>
            {" "} | Updating...
          </span>

        )}

      </div>


    </div>

  );

}


export default EmployeeDetails;

