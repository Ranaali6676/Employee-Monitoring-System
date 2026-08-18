import React, { useEffect, useState } from "react";

import {
  FaChartLine,
  FaUserClock,
  FaDesktop,
  FaGlobe,
  FaUserCheck,
  FaKeyboard,
  FaMouse,
  FaCheckCircle,
  FaTimesCircle,
  FaMinusCircle,
  FaArrowLeft,
  FaSyncAlt
} from "react-icons/fa";

import "../styles/DashboardPages.css";

const API_URL = "http://52.34.186.101:8000";

// ============================================================
// FORMAT TIME
// ============================================================

function formatTime(seconds) {
  if (!seconds || seconds <= 0) {
    return "0 min";
  }

  const hours = Math.floor(seconds / 3600);

  const minutes = Math.floor(
    (seconds % 3600) / 60
  );

  const remainingSeconds = Math.floor(
    seconds % 60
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
// PRODUCTIVITY
// ============================================================

function Productivity() {

  const [data, setData] = useState([]);

  const [lastUpdated, setLastUpdated] = useState(null);

  const [loading, setLoading] = useState(false);

  const [selectedDate, setSelectedDate] = useState(
    new Date().toISOString().split("T")[0]
  );

  // Selected employee
  const [selectedEmployee, setSelectedEmployee] =
    useState(null);

  // Employee detail
  const [employeeDetail, setEmployeeDetail] =
    useState(null);

  const [detailLoading, setDetailLoading] =
    useState(false);


  // ==========================================================
  // FETCH PRODUCTIVITY
  // ==========================================================

  const fetchProductivity = async () => {

    try {

      setLoading(true);

      const response = await fetch(
        `${API_URL}/productivity/?selected_date=${selectedDate}`
      );

      if (!response.ok) {
        throw new Error(
          `Productivity API Error: ${response.status}`
        );
      }

      const result = await response.json();

      console.log(
        "Productivity API:",
        result
      );

      setData(
        result.data || []
      );

      setLastUpdated(
        new Date()
      );

    } catch (error) {

      console.error(
        "Productivity Error:",
        error
      );

    } finally {

      setLoading(false);

    }
  };


  // ==========================================================
  // FETCH EMPLOYEE DETAIL
  // ==========================================================

  const fetchEmployeeDetail = async (employeeId) => {

    try {

      setDetailLoading(true);

      const response = await fetch(
        `${API_URL}/productivity/employee/${employeeId}?selected_date=${selectedDate}`
      );

      if (!response.ok) {
        throw new Error(
          `Employee Productivity API Error: ${response.status}`
        );
      }

      const result = await response.json();

      console.log(
        "Employee Productivity:",
        result
      );

      setEmployeeDetail(result);

    } catch (error) {

      console.error(
        "Employee Detail Error:",
        error
      );

      setEmployeeDetail(null);

    } finally {

      setDetailLoading(false);

    }
  };


  // ==========================================================
  // DATE CHANGE + REAL TIME REFRESH
  // ==========================================================

  useEffect(() => {

    fetchProductivity();

    const interval = setInterval(() => {

      fetchProductivity();

    }, 30000);

    return () => {

      clearInterval(interval);

    };

  }, [selectedDate]);


  // ==========================================================
  // EMPLOYEE CLICK
  // ==========================================================

  const handleEmployeeClick = (employee) => {

    setSelectedEmployee(employee);

    fetchEmployeeDetail(
      employee.employee_id
    );

  };


  // ==========================================================
  // CLOSE EMPLOYEE DETAIL
  // ==========================================================

  const closeEmployeeDetail = () => {

    setSelectedEmployee(null);

    setEmployeeDetail(null);

  };


  // ==========================================================
  // UPDATE DETAIL WHEN DATE CHANGES
  // ==========================================================

  useEffect(() => {

    if (selectedEmployee) {

      fetchEmployeeDetail(
        selectedEmployee.employee_id
      );

    }

  }, [selectedDate]);


  // ==========================================================
  // UPDATE SELECTED EMPLOYEE FROM LIVE DATA
  // ==========================================================

  useEffect(() => {

    if (selectedEmployee) {

      const updatedEmployee = data.find(
        emp =>
          emp.employee_id ===
          selectedEmployee.employee_id
      );

      if (updatedEmployee) {

        setSelectedEmployee(
          updatedEmployee
        );

      }

    }

  }, [data]);


  // ==========================================================
  // TOTALS
  // ==========================================================

  const totalActiveLogs = data.reduce(
    (sum, item) =>
      sum + (item.active_logs || 0),
    0
  );

  const totalAppTime = data.reduce(
    (sum, item) =>
      sum + (item.app_time_seconds || 0),
    0
  );

  const totalWebsiteTime = data.reduce(
    (sum, item) =>
      sum + (item.website_time_seconds || 0),
    0
  );

  const totalIdleTime = data.reduce(
    (sum, item) =>
      sum + (item.idle_seconds || 0),
    0
  );

  const totalKeystrokes = data.reduce(
    (sum, item) =>
      sum + (item.keystrokes || 0),
    0
  );

  const totalMouseEvents = data.reduce(
    (sum, item) =>
      sum + (item.mouse_events || 0),
    0
  );


  // ==========================================================
  // EMPLOYEE DETAIL
  // ==========================================================

  if (selectedEmployee) {

    const emp =
      employeeDetail || selectedEmployee;

    const productiveSeconds =
      emp.productive_seconds || 0;

    const nonProductiveSeconds =
      emp.non_productive_seconds || 0;

    const neutralSeconds =
      emp.neutral_seconds || 0;

    const categoryTotal =
      productiveSeconds +
      nonProductiveSeconds +
      neutralSeconds;


    const productivePercentage =
      categoryTotal > 0
        ? Math.round(
            (productiveSeconds / categoryTotal) * 100
          )
        : 0;

    const nonProductivePercentage =
      categoryTotal > 0
        ? Math.round(
            (nonProductiveSeconds / categoryTotal) * 100
          )
        : 0;

    const neutralPercentage =
      categoryTotal > 0
        ? Math.round(
            (neutralSeconds / categoryTotal) * 100
          )
        : 0;


    return (

      <div className="page-container">

        {/* ================================================== */}
        {/* DETAIL HEADER */}
        {/* ================================================== */}

        <div className="page-header">

          <div>

            <button
              onClick={closeEmployeeDetail}
              style={{
                border: "none",
                background: "#6C5CE7",
                color: "#FFFFFF",
                cursor: "pointer",
                fontSize: "14px",
                fontWeight: "500",
                padding: "8px 14px",
                borderRadius: "6px",
                marginBottom: "8px",
                display: "inline-flex",
                alignItems: "center",
                gap: "6px"
              }}
            >

              <FaArrowLeft />

              Back to Employees

            </button>


            <h1>
              {emp.employee_name}
            </h1>


            <p>
              Productivity details for{" "}
              <strong>
                {selectedDate}
              </strong>
            </p>


            <p style={{ fontSize: "12px" }}>

              🟢 Live Updating

              {lastUpdated &&
                ` | Updated: ${lastUpdated.toLocaleTimeString()}`
              }

            </p>

          </div>


          {/* DATE */}

          <div>

            <label
              style={{
                fontSize: "13px",
                marginRight: "8px"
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
            />

          </div>

        </div>


        {/* ================================================== */}
        {/* LOADING */}
        {/* ================================================== */}

        {detailLoading && (

          <p
            style={{
              marginBottom: "15px",
              color: "#777"
            }}
          >
            Loading employee productivity...
          </p>

        )}


        {/* ================================================== */}
        {/* EMPLOYEE KPI CARDS */}
        {/* ================================================== */}

        <div className="dashboard-cards">


          <div className="dashboard-card">

            <FaChartLine />

            <div>

              <h3>
                Productivity
              </h3>

              <h2>
                {emp.productivity || 0}%
              </h2>

            </div>

          </div>


          <div className="dashboard-card">

            <FaDesktop />

            <div>

              <h3>
                App Time
              </h3>

              <h2>
                {formatTime(
                  emp.app_time_seconds
                )}
              </h2>

            </div>

          </div>


          <div className="dashboard-card">

            <FaGlobe />

            <div>

              <h3>
                Website Time
              </h3>

              <h2>
                {formatTime(
                  emp.website_time_seconds
                )}
              </h2>

            </div>

          </div>


          <div className="dashboard-card">

            <FaUserClock />

            <div>

              <h3>
                Idle Time
              </h3>

              <h2>
                {formatTime(
                  emp.idle_seconds
                )}
              </h2>

            </div>

          </div>


          <div className="dashboard-card">

            <FaKeyboard />

            <div>

              <h3>
                Keystrokes
              </h3>

              <h2>
                {(emp.keystrokes || 0).toLocaleString()}
              </h2>

            </div>

          </div>


          <div className="dashboard-card">

            <FaMouse />

            <div>

              <h3>
                Mouse Events
              </h3>

              <h2>
                {(emp.mouse_events || 0).toLocaleString()}
              </h2>

            </div>

          </div>

        </div>


        {/* ================================================== */}
        {/* PRODUCTIVITY BREAKDOWN */}
        {/* ================================================== */}

        <div className="table-box">

          <h2>
            Productivity Breakdown
          </h2>


          <table>

            <thead>

              <tr>

                <th>
                  Category
                </th>

                <th>
                  Time
                </th>

                <th>
                  Percentage
                </th>

              </tr>

            </thead>


            <tbody>


              <tr>

                <td>
                  <FaCheckCircle />
                  {" "} Productive
                </td>

                <td>
                  {formatTime(
                    productiveSeconds
                  )}
                </td>

                <td>
                  {productivePercentage}%
                </td>

              </tr>


              <tr>

                <td>
                  <FaTimesCircle />
                  {" "} Non Productive
                </td>

                <td>
                  {formatTime(
                    nonProductiveSeconds
                  )}
                </td>

                <td>
                  {nonProductivePercentage}%
                </td>

              </tr>


              <tr>

                <td>
                  <FaMinusCircle />
                  {" "} Neutral
                </td>

                <td>
                  {formatTime(
                    neutralSeconds
                  )}
                </td>

                <td>
                  {neutralPercentage}%
                </td>

              </tr>


            </tbody>

          </table>

        </div>


        {/* ================================================== */}
        {/* ACTIVITY SUMMARY */}
        {/* ================================================== */}

        <div className="table-box">

          <h2>
            Activity Summary
          </h2>


          <table>

            <thead>

              <tr>

                <th>
                  Active Logs
                </th>

                <th>
                  Idle Logs
                </th>

                <th>
                  Status
                </th>

                <th>
                  Time Score
                </th>

              </tr>

            </thead>


            <tbody>

              <tr>

                <td>
                  {emp.active_logs || 0}
                </td>

                <td>
                  {emp.idle_logs || 0}
                </td>

                <td>

                  <span
                    className={
                      emp.current_status === "Active"
                        ? "status-active"
                        :
                      emp.current_status === "Idle"
                        ? "status-idle"
                        :
                      "status-offline"
                    }
                  >

                    <FaUserCheck />

                    {" "}

                    {emp.current_status || "Offline"}

                  </span>

                </td>

                <td>
                  {emp.time_score || 0}%
                </td>

              </tr>

            </tbody>

          </table>

        </div>


        {/* ================================================== */}
        {/* APPLICATIONS */}
        {/* ================================================== */}

        <div className="table-box">

          <h2>
            Applications
          </h2>


          {detailLoading ? (

            <p>
              Loading applications...
            </p>

          ) : emp.applications &&
            emp.applications.length > 0 ? (

            <table>

              <thead>

                <tr>

                  <th>
                    Application
                  </th>

                  <th>
                    Time
                  </th>

                  <th>
                    Category
                  </th>

                </tr>

              </thead>


              <tbody>

                {emp.applications.map(
                  (app, index) => (

                    <tr key={index}>

                      <td>
                        {app.application}
                      </td>

                      <td>
                        {formatTime(
                          app.duration
                        )}
                      </td>

                      <td>
                        {app.category}
                      </td>

                    </tr>

                  )
                )}

              </tbody>

            </table>

          ) : (

            <p>
              No application data for this date.
            </p>

          )}

        </div>


        {/* ================================================== */}
        {/* WEBSITES */}
        {/* ================================================== */}

        <div className="table-box">

          <h2>
            Websites
          </h2>


          {detailLoading ? (

            <p>
              Loading websites...
            </p>

          ) : emp.websites &&
            emp.websites.length > 0 ? (

            <table>

              <thead>

                <tr>

                  <th>
                    Website
                  </th>

                  <th>
                    Time
                  </th>

                  <th>
                    Category
                  </th>

                </tr>

              </thead>


              <tbody>

                {emp.websites.map(
                  (website, index) => (

                    <tr key={index}>

                      <td>
                        {website.website || "Unknown"}
                      </td>

                      <td>
                        {formatTime(
                          website.duration
                        )}
                      </td>

                      <td>
                        {website.category}
                      </td>

                    </tr>

                  )
                )}

              </tbody>

            </table>

          ) : (

            <p>
              No website data for this date.
            </p>

          )}

        </div>

      </div>

    );

  }


  // ==========================================================
  // MAIN PRODUCTIVITY PAGE
  // ==========================================================

  return (

    <div className="page-container">

      {/* ================================================== */}
      {/* HEADER */}
      {/* ================================================== */}

      <div className="page-header">

        <div>

          <h1>
            Productivity Analytics
          </h1>

          <p>
            Employee productivity overview
          </p>


          <p style={{ fontSize: "12px" }}>

            🟢 Live Updating

            {loading
              ? " | Updating..."
              : lastUpdated
              ? ` | Updated: ${lastUpdated.toLocaleTimeString()}`
              : ""
            }

          </p>

        </div>


        {/* DATE FILTER */}

        <div>

          <label
            style={{
              fontSize: "13px",
              marginRight: "8px"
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
          />


          <button
            onClick={fetchProductivity}
            style={{
              marginLeft: "10px",
              padding: "7px 10px",
              cursor: "pointer"
            }}
            title="Refresh"
          >

            <FaSyncAlt />

          </button>

        </div>

      </div>


      {/* ================================================== */}
      {/* DASHBOARD CARDS */}
      {/* ================================================== */}

      <div className="dashboard-cards">


        <div className="dashboard-card">

          <FaChartLine />

          <div>

            <h3>
              Employees
            </h3>

            <h2>
              {data.length}
            </h2>

          </div>

        </div>


        <div className="dashboard-card">

          <FaUserClock />

          <div>

            <h3>
              Active Logs
            </h3>

            <h2>
              {totalActiveLogs}
            </h2>

          </div>

        </div>


        <div className="dashboard-card">

          <FaDesktop />

          <div>

            <h3>
              App Time
            </h3>

            <h2>
              {formatTime(
                totalAppTime
              )}
            </h2>

          </div>

        </div>


        <div className="dashboard-card">

          <FaGlobe />

          <div>

            <h3>
              Website Time
            </h3>

            <h2>
              {formatTime(
                totalWebsiteTime
              )}
            </h2>

          </div>

        </div>


        <div className="dashboard-card">

          <FaUserClock />

          <div>

            <h3>
              Idle Time
            </h3>

            <h2>
              {formatTime(
                totalIdleTime
              )}
            </h2>

          </div>

        </div>


        <div className="dashboard-card">

          <FaKeyboard />

          <div>

            <h3>
              Keystrokes
            </h3>

            <h2>
              {totalKeystrokes.toLocaleString()}
            </h2>

          </div>

        </div>


        <div className="dashboard-card">

          <FaMouse />

          <div>

            <h3>
              Mouse Events
            </h3>

            <h2>
              {totalMouseEvents.toLocaleString()}
            </h2>

          </div>

        </div>

      </div>


      {/* ================================================== */}
      {/* EMPLOYEE PRODUCTIVITY */}
      {/* ================================================== */}

      <div className="table-box">

        <h2>
          Employee Productivity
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
                App Time
              </th>

              <th>
                Website Time
              </th>

              <th>
                Idle Time
              </th>

              <th>
                Keystrokes
              </th>

              <th>
                Mouse Events
              </th>

              <th>
                Productivity
              </th>

            </tr>

          </thead>


          <tbody>

            {data.length > 0 ? (

              data.map(emp => (

                <tr
                  key={emp.employee_id}
                  onClick={() =>
                    handleEmployeeClick(emp)
                  }
                  style={{
                    cursor: "pointer"
                  }}
                >

                  <td>

                    <strong>
                      {emp.employee_name}
                    </strong>

                  </td>


                  <td>

                    <span
                      className={
                        emp.current_status === "Active"
                          ? "status-active"
                          :
                        emp.current_status === "Idle"
                          ? "status-idle"
                          :
                        "status-offline"
                      }
                    >

                      <FaUserCheck />

                      {" "}

                      {emp.current_status || "Offline"}

                    </span>

                  </td>


                  <td>
                    {formatTime(
                      emp.app_time_seconds
                    )}
                  </td>


                  <td>
                    {formatTime(
                      emp.website_time_seconds
                    )}
                  </td>


                  <td>
                    {formatTime(
                      emp.idle_seconds
                    )}
                  </td>


                  <td>
                    {(emp.keystrokes || 0).toLocaleString()}
                  </td>


                  <td>
                    {(emp.mouse_events || 0).toLocaleString()}
                  </td>


                  <td>

                    <div className="progress-box">

                      <div
                        className="progress-fill"
                        style={{
                          width: `${emp.productivity || 0}%`
                        }}
                      />

                    </div>


                    <div className="progress-text">

                      {emp.productivity || 0}%

                    </div>

                  </td>

                </tr>

              ))

            ) : (

              <tr>

                <td colSpan="8">

                  {loading
                    ? "Loading Productivity Data..."
                    : "No Productivity Data"
                  }

                </td>

              </tr>

            )}

          </tbody>

        </table>

      </div>

    </div>

  );

}


export default Productivity;