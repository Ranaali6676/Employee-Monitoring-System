import { useEffect, useState } from "react";
import "./Attendance.css";

const API_URL = "http://52.34.186.101:8000";

function Attendance() {
  const [attendance, setAttendance] = useState([]);
  const [employees, setEmployees] = useState([]);

  const [showModal, setShowModal] = useState(false);
  const [editMode, setEditMode] = useState(false);
  const [selectedId, setSelectedId] = useState(null);

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");
  const [dateFilter, setDateFilter] = useState("");

  // Used to refresh live working time on screen
  const [currentTime, setCurrentTime] = useState(Date.now());

  const [formData, setFormData] = useState({
    employee_id: "",
    date: "",
    check_in: "",
    check_out: "",
    working_hours: "",
    status: "Present",
  });

  // ============================================================
  // FORMAT DATE
  // ============================================================

  const formatDate = (dateValue) => {
    if (!dateValue) {
      return "-";
    }

    const value = String(dateValue).split("T")[0];
    const parts = value.split("-");

    if (parts.length !== 3) {
      return value;
    }

    const date = new Date(
      Number(parts[0]),
      Number(parts[1]) - 1,
      Number(parts[2])
    );

    if (Number.isNaN(date.getTime())) {
      return value;
    }

    return date.toLocaleDateString("en-GB", {
      day: "2-digit",
      month: "short",
      year: "numeric",
    });
  };

  // ============================================================
  // FORMAT PAKISTAN TIME
  // ============================================================

  const formatTime = (timeValue) => {
    if (!timeValue) {
      return "-";
    }

    try {
      const value = String(timeValue).trim();

      // Backend local Pakistan time:
      // 15:12:00
      if (/^\d{2}:\d{2}(:\d{2})?/.test(value)) {
        const parts = value.split(":").map(Number);

        const hours = parts[0];
        const minutes = parts[1];

        if (
          Number.isNaN(hours) ||
          Number.isNaN(minutes)
        ) {
          return value;
        }

        const suffix = hours >= 12 ? "PM" : "AM";
        const displayHour = hours % 12 || 12;

        return `${displayHour}:${String(minutes).padStart(
          2,
          "0"
        )} ${suffix}`;
      }

      // Full datetime
      if (
        value.includes("T") ||
        value.includes(" ")
      ) {
        let normalized = value.replace(" ", "T");

        normalized = normalized.replace(
          /\.(\d{3})\d+/,
          ".$1"
        );

        const date = new Date(normalized);

        if (Number.isNaN(date.getTime())) {
          return value;
        }

        return date.toLocaleTimeString("en-US", {
          timeZone: "Asia/Karachi",
          hour: "numeric",
          minute: "2-digit",
          hour12: true,
        });
      }

      return value;
    } catch (error) {
      console.error(
        "Time formatting error:",
        error
      );

      return String(timeValue);
    }
  };

  // ============================================================
  // GET FORM TIME
  // ============================================================

  const getFormTime = (timeValue) => {
    if (!timeValue) {
      return "";
    }

    try {
      const value = String(timeValue).trim();

      if (/^\d{2}:\d{2}/.test(value)) {
        return value.slice(0, 5);
      }

      if (
        value.includes("T") ||
        value.includes(" ")
      ) {
        const normalized = value.replace(
          " ",
          "T"
        );

        const date = new Date(normalized);

        if (Number.isNaN(date.getTime())) {
          return "";
        }

        return new Intl.DateTimeFormat("en-GB", {
          timeZone: "Asia/Karachi",
          hour: "2-digit",
          minute: "2-digit",
          hour12: false,
        }).format(date);
      }

      return "";
    } catch (error) {
      console.error(
        "Form time error:",
        error
      );

      return "";
    }
  };

  // ============================================================
  // PARSE CHECK-IN TIME
  // ============================================================

  const parseCheckInDate = (item) => {
    if (!item?.check_in) {
      return null;
    }

    try {
      const checkIn = String(item.check_in).trim();

      // Full datetime
      if (
        checkIn.includes("T") ||
        checkIn.includes(" ")
      ) {
        const normalized = checkIn.replace(
          " ",
          "T"
        );

        const date = new Date(normalized);

        if (!Number.isNaN(date.getTime())) {
          return date;
        }
      }

      // Local Pakistan time only: HH:mm:ss
      if (/^\d{2}:\d{2}/.test(checkIn)) {
        const dateValue = item.date
          ? String(item.date).split("T")[0]
          : new Date()
              .toISOString()
              .split("T")[0];

        const [year, month, day] =
          dateValue.split("-").map(Number);

        const [hours, minutes, seconds = 0] =
          checkIn.split(":").map(Number);

        /*
         * Create Pakistan-local equivalent.
         * Pakistan is UTC+05:00.
         */
        const utcMillis = Date.UTC(
          year,
          month - 1,
          day,
          hours - 5,
          minutes,
          seconds
        );

        return new Date(utcMillis);
      }

      return null;
    } catch (error) {
      console.error(
        "Check-in parse error:",
        error
      );

      return null;
    }
  };

  // ============================================================
  // FORMAT SECONDS
  // ============================================================

  const formatWorkingSeconds = (seconds) => {
    const totalSeconds = Math.max(
      0,
      Math.floor(Number(seconds) || 0)
    );

    const hours = Math.floor(
      totalSeconds / 3600
    );

    const minutes = Math.floor(
      (totalSeconds % 3600) / 60
    );

    const remainingSeconds =
      totalSeconds % 60;

    return `${hours}h ${String(minutes).padStart(
      2,
      "0"
    )}m`;
  };

  // ============================================================
  // GET WORKING HOURS
  //
  // Priority:
  //
  // 1. Backend working_seconds
  // 2. Backend working_hours
  // 3. Live calculation for Running employee
  //
  // This keeps frontend synchronized with backend while
  // allowing the displayed timer to continue moving.
  // ============================================================

  const getWorkingHours = (item) => {
    // ----------------------------------------------------------
    // Backend working_seconds
    // ----------------------------------------------------------

    if (
      item?.working_seconds !== undefined &&
      item?.working_seconds !== null
    ) {
      const backendSeconds = Number(
        item.working_seconds
      );

      if (
        !Number.isNaN(backendSeconds) &&
        backendSeconds > 0
      ) {
        // If running, add only the time since the last
        // backend heartbeat when possible.
        if (
          String(item.status).toLowerCase() ===
            "present" &&
          !item.check_out &&
          item.last_heartbeat
        ) {
          try {
            const heartbeatDate =
              new Date(item.last_heartbeat);

            if (
              !Number.isNaN(
                heartbeatDate.getTime()
              )
            ) {
              const extraSeconds = Math.max(
                0,
                Math.floor(
                  (currentTime -
                    heartbeatDate.getTime()) /
                    1000
                )
              );

              return formatWorkingSeconds(
                backendSeconds +
                  extraSeconds
              );
            }
          } catch (error) {
            console.error(
              "Heartbeat time error:",
              error
            );
          }
        }

        return formatWorkingSeconds(
          backendSeconds
        );
      }
    }

    // ----------------------------------------------------------
    // If backend already gives working_hours
    // ----------------------------------------------------------

    if (
      item?.working_hours &&
      item.working_hours !== "0h 00m"
    ) {
      return item.working_hours;
    }

    // ----------------------------------------------------------
    // Live fallback
    // ----------------------------------------------------------

    if (
      String(item?.status).toLowerCase() ===
        "present" &&
      !item?.check_out
    ) {
      const checkInDate =
        parseCheckInDate(item);

      if (checkInDate) {
        const elapsedSeconds = Math.max(
          0,
          Math.floor(
            (currentTime -
              checkInDate.getTime()) /
              1000
          )
        );

        return formatWorkingSeconds(
          elapsedSeconds
        );
      }
    }

    return item?.working_hours || "0h 00m";
  };

  // ============================================================
  // FETCH ATTENDANCE
  // ============================================================

  const fetchAttendance = async () => {
    try {
      const response = await fetch(
        `${API_URL}/attendance/today`
      );

      if (!response.ok) {
        throw new Error(
          "Failed to fetch attendance"
        );
      }

      const data = await response.json();

      setAttendance(
        Array.isArray(data)
          ? data
          : []
      );
    } catch (error) {
      console.error(
        "Attendance fetch error:",
        error
      );

      setAttendance([]);
    }
  };

  // ============================================================
  // FETCH EMPLOYEES
  // ============================================================

  const fetchEmployees = async () => {
    try {
      const response = await fetch(
        `${API_URL}/employees/`
      );

      if (!response.ok) {
        throw new Error(
          "Failed to fetch employees"
        );
      }

      const data = await response.json();

      setEmployees(
        Array.isArray(data)
          ? data
          : []
      );
    } catch (error) {
      console.error(
        "Employees fetch error:",
        error
      );

      setEmployees([]);
    }
  };

  // ============================================================
  // INITIAL LOAD
  //
  // Attendance refreshes every 5 seconds.
  // Live display updates every 1 second.
  // ============================================================

  useEffect(() => {
    fetchAttendance();
    fetchEmployees();

    const attendanceInterval =
      setInterval(() => {
        fetchAttendance();
      }, 5000);

    const clockInterval =
      setInterval(() => {
        setCurrentTime(Date.now());
      }, 1000);

    return () => {
      clearInterval(
        attendanceInterval
      );

      clearInterval(
        clockInterval
      );
    };
  }, []);

  // ============================================================
  // INPUT CHANGE
  // ============================================================

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
  };

  // ============================================================
  // EDIT ATTENDANCE
  // ============================================================

  const handleEdit = (item) => {
    setEditMode(true);
    setSelectedId(item.id);

    setFormData({
      employee_id:
        item.employee_id || "",

      date:
        item.date || "",

      check_in:
        getFormTime(item.check_in),

      check_out:
        getFormTime(item.check_out),

      working_hours:
        item.working_hours || "",

      status:
        item.status || "Present",
    });

    setShowModal(true);
  };

  // ============================================================
  // ADD ATTENDANCE
  // ============================================================

  const handleAdd = () => {
    setEditMode(false);
    setSelectedId(null);

    setFormData({
      employee_id: "",
      date: "",
      check_in: "",
      check_out: "",
      working_hours: "",
      status: "Present",
    });

    setShowModal(true);
  };

  // ============================================================
  // MANUAL CHECKOUT
  // ============================================================

  const performManualCheckout = async (
    employeeId,
    checkoutTime
  ) => {
    if (!checkoutTime) {
      return false;
    }

    const response = await fetch(
      `${API_URL}/work-session/manual-checkout/${employeeId}`,
      {
        method: "POST",

        headers: {
          "Content-Type":
            "application/json",
        },

        body: JSON.stringify({
          checkout_time:
            checkoutTime,
        }),
      }
    );

    const data =
      await response.json();

    if (!response.ok) {
      throw new Error(
        data.detail ||
          "Failed to checkout employee"
      );
    }

    return true;
  };

  // ============================================================
  // SUBMIT
  // ============================================================

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!formData.employee_id) {
      alert(
        "Please select an employee."
      );
      return;
    }

    if (!formData.date) {
      alert(
        "Please select a date."
      );
      return;
    }

    try {
      // ========================================================
      // MANUAL CHECKOUT
      // ========================================================

      if (
        editMode &&
        formData.check_out
      ) {
        const confirmed =
          window.confirm(
            `Checkout ${formData.employee_id} at ${formatTime(
              formData.check_out
            )} Pakistan time?`
          );

        if (!confirmed) {
          return;
        }

        await performManualCheckout(
          formData.employee_id,
          formData.check_out
        );

        setShowModal(false);
        setEditMode(false);
        setSelectedId(null);

        await fetchAttendance();

        alert(
          "Employee checked out successfully. Working hours are now frozen."
        );

        return;
      }

      // ========================================================
      // NORMAL ADD / EDIT ATTENDANCE
      // ========================================================

      const url = editMode
        ? `${API_URL}/attendance/${selectedId}`
        : `${API_URL}/attendance/`;

      const method = editMode
        ? "PUT"
        : "POST";

      const response = await fetch(
        url,
        {
          method,

          headers: {
            "Content-Type":
              "application/json",
          },

          body: JSON.stringify(
            formData
          ),
        }
      );

      const data =
        await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail ||
            "Failed to save attendance"
        );
      }

      setShowModal(false);
      setEditMode(false);
      setSelectedId(null);

      await fetchAttendance();
    } catch (error) {
      console.error(
        "Save attendance error:",
        error
      );

      alert(error.message);
    }
  };

  // ============================================================
  // DELETE
  // ============================================================

  const handleDelete = async (id) => {
    if (!id) {
      alert(
        "Attendance not marked yet."
      );
      return;
    }

    const confirmed =
      window.confirm(
        "Are you sure you want to delete this attendance?"
      );

    if (!confirmed) {
      return;
    }

    try {
      const response = await fetch(
        `${API_URL}/attendance/${id}`,
        {
          method: "DELETE",
        }
      );

      const data =
        await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail ||
            "Failed to delete attendance"
        );
      }

      await fetchAttendance();
    } catch (error) {
      console.error(
        "Delete attendance error:",
        error
      );

      alert(error.message);
    }
  };

  // ============================================================
  // FILTER
  // ============================================================

  const filteredAttendance =
    attendance.filter((item) => {
      const employeeName =
        String(
          item.employee_name || ""
        ).toLowerCase();

      const employeeId =
        String(
          item.employee_id || ""
        ).toLowerCase();

      const searchValue =
        search.toLowerCase();

      const searchMatch =
        employeeName.includes(
          searchValue
        ) ||
        employeeId.includes(
          searchValue
        );

      const statusMatch =
        statusFilter === "All" ||
        item.status ===
          statusFilter;

      const dateMatch =
        dateFilter === "" ||
        item.date === dateFilter;

      return (
        searchMatch &&
        statusMatch &&
        dateMatch
      );
    });

  // ============================================================
  // COUNTS
  // ============================================================

  const presentCount =
    attendance.filter(
      (item) =>
        item.status === "Present"
    ).length;

  const absentCount =
    attendance.filter(
      (item) =>
        item.status === "Absent"
    ).length;

  const lateCount =
    attendance.filter(
      (item) =>
        item.status === "Late"
    ).length;

  const notMarkedCount =
    attendance.filter(
      (item) =>
        item.status ===
        "Not Marked"
    ).length;

  // ============================================================
  // RENDER
  // ============================================================

  return (
    <div className="attendance-page">

      <h1>Attendance</h1>

      <p>
        Monitor employee attendance
        and working hours
      </p>

      <button
        className="add-btn"
        onClick={handleAdd}
      >
        + Mark Attendance
      </button>

      {/* SUMMARY CARDS */}

      <div className="attendance-cards">

        <div className="card">
          <h3>Total Records</h3>
          <h2>
            {attendance.length}
          </h2>
        </div>

        <div className="card">
          <h3>Present</h3>
          <h2>
            {presentCount}
          </h2>
        </div>

        <div className="card">
          <h3>Absent</h3>
          <h2>
            {absentCount}
          </h2>
        </div>

        <div className="card">
          <h3>Late</h3>
          <h2>
            {lateCount}
          </h2>
        </div>

        <div className="card">
          <h3>Not Marked</h3>
          <h2>
            {notMarkedCount}
          </h2>
        </div>

      </div>

      {/* FILTERS */}

      <div className="filters">

        <input
          type="text"
          placeholder="Search Employee..."
          value={search}
          onChange={(e) =>
            setSearch(
              e.target.value
            )
          }
        />

        <select
          value={statusFilter}
          onChange={(e) =>
            setStatusFilter(
              e.target.value
            )
          }
        >
          <option value="All">
            All Status
          </option>

          <option value="Present">
            Present
          </option>

          <option value="Late">
            Late
          </option>

          <option value="Absent">
            Absent
          </option>

          <option value="Not Marked">
            Not Marked
          </option>
        </select>

        <input
          type="date"
          value={dateFilter}
          onChange={(e) =>
            setDateFilter(
              e.target.value
            )
          }
        />

      </div>

      {/* TABLE */}

      <table>

        <thead>
          <tr>
            <th>Employee ID</th>
            <th>Employee</th>
            <th>Department</th>
            <th>Date</th>
            <th>Check In</th>
            <th>Check Out</th>
            <th>Working Hours</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>

        <tbody>

          {filteredAttendance.length > 0 ? (

            filteredAttendance.map(
              (item) => (

                <tr
                  key={
                    item.id ||
                    `${item.employee_id}-${item.date}`
                  }
                >

                  <td>
                    {item.employee_id ||
                      "-"}
                  </td>

                  <td>
                    {item.employee_name ||
                      "Unknown"}
                  </td>

                  <td>
                    {item.department ||
                      "-"}
                  </td>

                  <td className="attendance-date">
                    {formatDate(
                      item.date
                    )}
                  </td>

                  <td className="attendance-time">
                    {formatTime(
                      item.check_in
                    )}
                  </td>

                  <td className="attendance-time">
                    {formatTime(
                      item.check_out
                    )}
                  </td>

                  <td>
                    <strong>
                      {getWorkingHours(
                        item
                      )}
                    </strong>
                  </td>

                  <td>

                    <span
                      className={`status-badge ${
                        String(
                          item.status ||
                            "Not Marked"
                        )
                          .toLowerCase()
                          .replace(
                            /\s+/g,
                            "-"
                          )
                      }`}
                    >
                      {item.status ||
                        "Not Marked"}
                    </span>

                  </td>

                  <td>

                    <div className="action-buttons">

                      {item.status ===
                      "Not Marked" ? (

                        <button
                          className="edit-btn"
                          onClick={() => {

                            setEditMode(
                              false
                            );

                            setSelectedId(
                              null
                            );

                            setFormData({
                              employee_id:
                                item.employee_id ||
                                "",

                              date:
                                item.date ||
                                "",

                              check_in:
                                "",

                              check_out:
                                "",

                              working_hours:
                                "",

                              status:
                                "Present",
                            });

                            setShowModal(
                              true
                            );
                          }}
                        >
                          Mark
                        </button>

                      ) : (

                        <>

                          <button
                            className="edit-btn"
                            onClick={() =>
                              handleEdit(
                                item
                              )
                            }
                          >
                            Edit
                          </button>

                          <button
                            className="delete-btn"
                            onClick={() =>
                              handleDelete(
                                item.id
                              )
                            }
                          >
                            Delete
                          </button>

                        </>

                      )}

                    </div>

                  </td>

                </tr>

              )
            )

          ) : (

            <tr>
              <td colSpan="9">
                No Attendance Data Found
              </td>
            </tr>

          )}

        </tbody>

      </table>

      {/* MODAL */}

      {showModal && (

        <div className="modal">

          <div className="modal-content">

            <h2>
              {editMode
                ? "Edit Attendance"
                : "Mark Attendance"}
            </h2>

            <select
              name="employee_id"
              value={
                formData.employee_id
              }
              onChange={
                handleChange
              }
              disabled={editMode}
            >

              <option value="">
                Select Employee
              </option>

              {employees.map(
                (emp) => (

                  <option
                    key={emp.id}
                    value={emp.id}
                  >
                    {emp.name}
                  </option>

                )
              )}

            </select>

            <input
              type="date"
              name="date"
              value={formData.date}
              onChange={
                handleChange
              }
            />

            <label>
              Check In
            </label>

            <input
              type="time"
              name="check_in"
              value={
                formData.check_in
              }
              onChange={
                handleChange
              }
            />

            <label>
              Check Out
            </label>

            <input
              type="time"
              name="check_out"
              value={
                formData.check_out
              }
              onChange={
                handleChange
              }
            />

            <small>
              Time is Pakistan local time.
            </small>

            <input
              type="text"
              name="working_hours"
              placeholder="Working Hours"
              value={
                formData.working_hours
              }
              onChange={
                handleChange
              }
            />

            <select
              name="status"
              value={
                formData.status
              }
              onChange={
                handleChange
              }
            >

              <option value="Present">
                Present
              </option>

              <option value="Late">
                Late
              </option>

              <option value="Absent">
                Absent
              </option>

              <option value="Not Marked">
                Not Marked
              </option>

            </select>

            <div className="modal-buttons">

              <button
                className="save-btn"
                onClick={
                  handleSubmit
                }
              >
                Save
              </button>

              <button
                className="cancel-btn"
                onClick={() =>
                  setShowModal(false)
                }
              >
                Cancel
              </button>

            </div>

          </div>

        </div>

      )}

    </div>
  );
}

export default Attendance;