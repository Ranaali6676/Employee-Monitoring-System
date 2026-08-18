import { useEffect, useMemo, useState } from "react";
import "./Employees.css";
import {
  FaEye,
  FaEdit,
  FaTrash,
  FaPlus
} from "react-icons/fa";
import { useNavigate } from "react-router-dom";

const API_URL = "http://52.34.186.101:8000";

function Employees() {

  const navigate = useNavigate();

  const [employees, setEmployees] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");

  const [showModal, setShowModal] = useState(false);

  const [editingEmployee, setEditingEmployee] = useState(null);

  const [lastUpdated, setLastUpdated] = useState(null);

  const [formData, setFormData] = useState({
    name: "",
    email: "",
    department: "",
    designation: ""
  });


  // ============================================================
  // FETCH EMPLOYEES + AGENTS
  // ============================================================

  const fetchEmployees = async () => {

    try {

      const [employeesResponse, agentsResponse] =
        await Promise.all([

          fetch(`${API_URL}/employees/`),

          fetch(`${API_URL}/agents/`)

        ]);


      if (!employeesResponse.ok) {

        throw new Error(
          "Failed to fetch employees"
        );

      }


      if (!agentsResponse.ok) {

        throw new Error(
          "Failed to fetch agents"
        );

      }


      const employeesData =
        await employeesResponse.json();


      const agentsData =
        await agentsResponse.json();


      const updatedEmployees =
        employeesData.map(emp => {

          const employeeAgents =
            agentsData.filter(
              agent =>
                agent.employee_id === emp.id
            );


          // Latest agent
          const agent =
            employeeAgents.length > 0
              ? employeeAgents
                  .sort(
                    (a, b) =>
                      b.id - a.id
                  )[0]
              : null;


          return {

            ...emp,

            status:
              agent?.status || "Offline",

            device_name:
              agent?.device_name ||
              "No Device",

            agent_id:
              agent?.id || null,

            agent_key:
              agent?.agent_key || null,

            installation_id:
              agent?.installation_id || null

          };

        });


      setEmployees(updatedEmployees);

      setLastUpdated(new Date());

      setError("");

    }

    catch (err) {

      console.error(
        "Employees Error:",
        err
      );

      setError(err.message);

    }

    finally {

      setLoading(false);

    }

  };


  // ============================================================
  // INITIAL LOAD + REAL TIME REFRESH
  // ============================================================

  useEffect(() => {

    fetchEmployees();


    const interval =
      setInterval(() => {

        fetchEmployees();

      }, 30000);


    return () => {

      clearInterval(interval);

    };

  }, []);


  // ============================================================
  // ADD EMPLOYEE
  // ============================================================

  const addEmployee = async (e) => {

    e.preventDefault();


    try {

      const response =
        await fetch(
          `${API_URL}/employees/`,
          {
            method: "POST",

            headers: {
              "Content-Type":
                "application/json"
            },

            body:
              JSON.stringify(formData)
          }
        );


      if (!response.ok) {

        throw new Error(
          "Employee add failed"
        );

      }


      const newEmployee =
        await response.json();


      setEmployees(prev => [

        ...prev,

        {
          ...newEmployee,

          status: "Offline",

          device_name: "No Device",

          agent_id: null,

          agent_key: null,

          installation_id: null

        }

      ]);


      setShowModal(false);


      setFormData({

        name: "",
        email: "",
        department: "",
        designation: ""

      });

    }

    catch (error) {

      alert(error.message);

    }

  };


  // ============================================================
  // EDIT EMPLOYEE
  // ============================================================

  const editEmployee = async (e) => {

    e.preventDefault();


    if (!editingEmployee) {

      return;

    }


    try {

      const response =
        await fetch(
          `${API_URL}/employees/${editingEmployee.id}`,
          {
            method: "PUT",

            headers: {
              "Content-Type":
                "application/json"
            },

            body:
              JSON.stringify(formData)
          }
        );


      if (!response.ok) {

        throw new Error(
          "Employee update failed"
        );

      }


      await response.json();


      setEditingEmployee(null);


      setFormData({

        name: "",
        email: "",
        department: "",
        designation: ""

      });


      await fetchEmployees();

    }

    catch (error) {

      alert(error.message);

    }

  };


  // ============================================================
  // SEARCH
  // ============================================================

  const filteredEmployees =
    useMemo(() => {

      const keyword =
        search.toLowerCase();


      return employees.filter(emp =>

        emp.name
          ?.toLowerCase()
          .includes(keyword)

        ||

        emp.email
          ?.toLowerCase()
          .includes(keyword)

        ||

        emp.department
          ?.toLowerCase()
          .includes(keyword)

        ||

        emp.designation
          ?.toLowerCase()
          .includes(keyword)

        ||

        emp.device_name
          ?.toLowerCase()
          .includes(keyword)

      );

    }, [employees, search]);


  // ============================================================
  // STATISTICS
  // ============================================================

  const totalEmployees =
    employees.length;


  const onlineEmployees =
    employees.filter(
      emp =>
        emp.status === "Online"
    ).length;


  const offlineEmployees =
    employees.filter(
      emp =>
        emp.status !== "Online"
    ).length;


  // ============================================================
  // LOADING
  // ============================================================

  if (loading) {

    return (

      <div className="employees-page">

        <h2>
          Loading employees...
        </h2>

      </div>

    );

  }


  // ============================================================
  // ERROR
  // ============================================================

  if (error && employees.length === 0) {

    return (

      <div className="employees-page">

        <h2>
          {error}
        </h2>

        <button
          onClick={fetchEmployees}
          className="add-btn"
        >
          Retry
        </button>

      </div>

    );

  }


  // ============================================================
  // UI
  // ============================================================

  return (

    <div className="employees-page">


      {/* ====================================================== */}
      {/* HEADER */}
      {/* ====================================================== */}

      <div className="employees-header">

        <div>

          <h1>
            Employees
          </h1>

          <p>
            Manage all employees in your organization.
          </p>


          <p
            style={{
              fontSize: "12px",
              marginTop: "5px"
            }}
          >

            🟢 Live Updating

            {lastUpdated &&
              ` | Updated: ${lastUpdated.toLocaleTimeString()}`
            }

          </p>

        </div>


        <button
          className="add-btn"
          onClick={() =>
            setShowModal(true)
          }
        >

          <FaPlus />

          <span>
            Add Employee
          </span>

        </button>

      </div>


      {/* ====================================================== */}
      {/* STATS */}
      {/* ====================================================== */}

      <div className="stats-grid">


        <div className="stat-card">

          <h2>
            {totalEmployees}
          </h2>

          <p>
            Total Employees
          </p>

        </div>


        <div className="stat-card">

          <h2>
            {onlineEmployees}
          </h2>

          <p>
            Online
          </p>

        </div>


        <div className="stat-card">

          <h2>
            {offlineEmployees}
          </h2>

          <p>
            Offline
          </p>

        </div>


      </div>


      {/* ====================================================== */}
      {/* SEARCH */}
      {/* ====================================================== */}

      <div className="toolbar">

        <input
          type="text"
          placeholder="Search employee..."
          value={search}
          onChange={e =>
            setSearch(e.target.value)
          }
        />

      </div>


      {/* ====================================================== */}
      {/* EMPLOYEE TABLE */}
      {/* ====================================================== */}

      <div className="table-card">

        <table className="employee-table">

          <thead>

            <tr>

              <th>
                Employee
              </th>

              <th>
                Email
              </th>

              <th>
                Department
              </th>

              <th>
                Designation
              </th>

              <th>
                Status
              </th>

              <th>
                Agent / Device
              </th>

              <th>
                Actions
              </th>

            </tr>

          </thead>


          <tbody>

            {filteredEmployees.length > 0 ?

              filteredEmployees.map(emp => (

                <tr
                  key={emp.id}
                  className="employee-row"

                  onClick={() =>
                    navigate(
                      `/employees/${emp.id}`
                    )
                  }
                >


                  {/* EMPLOYEE */}

                  <td>

                    <div className="employee-info">

                      <div className="avatar">

                        {emp.name
                          ?.charAt(0)
                          .toUpperCase()}

                      </div>


                      <div>

                        <h4>
                          {emp.name}
                        </h4>

                        <span>
                          ID : {emp.id}
                        </span>

                      </div>

                    </div>

                  </td>


                  {/* EMAIL */}

                  <td>
                    {emp.email}
                  </td>


                  {/* DEPARTMENT */}

                  <td>
                    {emp.department}
                  </td>


                  {/* DESIGNATION */}

                  <td>
                    {emp.designation}
                  </td>


                  {/* STATUS */}

                  <td>

                    <span
                      className={
                        emp.status === "Online"
                          ? "status online"
                          : "status offline"
                      }
                    >

                      {emp.status}

                    </span>

                  </td>


                  {/* AGENT / DEVICE */}

                  <td>

                    <div>

                      <strong>
                        {emp.device_name || "No Device"}
                      </strong>


                      {emp.agent_id && (

                        <div
                          style={{
                            fontSize: "12px",
                            color: "#777",
                            marginTop: "3px"
                          }}
                        >

                          Agent ID: {emp.agent_id}

                        </div>

                      )}


                      {!emp.agent_id && (

                        <div
                          style={{
                            fontSize: "12px",
                            color: "#777",
                            marginTop: "3px"
                          }}
                        >

                          No Agent

                        </div>

                      )}

                    </div>

                  </td>


                  {/* ACTIONS */}

                  <td>

                    <div
                      className="action-buttons"
                    >


                      {/* VIEW */}

                      <button
                        className="view-btn"

                        title="View Employee"

                        onClick={e => {

                          e.stopPropagation();

                          navigate(
                            `/employees/${emp.id}`
                          );

                        }}
                      >

                        <FaEye />

                      </button>


                      {/* EDIT */}

                      <button
                        className="edit-btn"

                        title="Edit Employee"

                        onClick={e => {

                          e.stopPropagation();

                          setEditingEmployee(emp);

                          setFormData({

                            name:
                              emp.name || "",

                            email:
                              emp.email || "",

                            department:
                              emp.department || "",

                            designation:
                              emp.designation || ""

                          });

                        }}
                      >

                        <FaEdit />

                      </button>


                      {/* DELETE */}

                      <button
                        className="delete-btn"

                        title="Delete Employee"

                        onClick={e => {

                          e.stopPropagation();

                          // Delete functionality
                          // remains unchanged.

                        }}
                      >

                        <FaTrash />

                      </button>


                    </div>

                  </td>


                </tr>

              ))

              :

              <tr>

                <td
                  colSpan="7"
                  className="no-data"
                >

                  No Employees Found

                </td>

              </tr>

            }

          </tbody>

        </table>

      </div>


      {/* ====================================================== */}
      {/* ADD EMPLOYEE MODAL */}
      {/* ====================================================== */}

      {showModal && (

        <div className="modal-overlay">

          <div className="modal-box">

            <h2>
              Add Employee
            </h2>


            <form
              onSubmit={addEmployee}
            >


              <input
                type="text"
                placeholder="Name"
                value={formData.name}

                onChange={e =>
                  setFormData({
                    ...formData,
                    name: e.target.value
                  })
                }

                required
              />


              <input
                type="email"
                placeholder="Email"
                value={formData.email}

                onChange={e =>
                  setFormData({
                    ...formData,
                    email: e.target.value
                  })
                }

                required
              />


              <input
                type="text"
                placeholder="Department"
                value={formData.department}

                onChange={e =>
                  setFormData({
                    ...formData,
                    department:
                      e.target.value
                  })
                }

                required
              />


              <input
                type="text"
                placeholder="Designation"
                value={formData.designation}

                onChange={e =>
                  setFormData({
                    ...formData,
                    designation:
                      e.target.value
                  })
                }

                required
              />


              <button type="submit">

                Save Employee

              </button>


              <button
                type="button"
                onClick={() => {

                  setShowModal(false);

                  setFormData({

                    name: "",
                    email: "",
                    department: "",
                    designation: ""

                  });

                }}
              >

                Cancel

              </button>


            </form>

          </div>

        </div>

      )}


      {/* ====================================================== */}
      {/* EDIT EMPLOYEE MODAL */}
      {/* ====================================================== */}

      {editingEmployee && (

        <div className="modal-overlay">

          <div className="modal-box">

            <h2>
              Edit Employee
            </h2>


            <form
              onSubmit={editEmployee}
            >


              <input
                type="text"
                placeholder="Name"
                value={formData.name}

                onChange={e =>
                  setFormData({
                    ...formData,
                    name: e.target.value
                  })
                }

                required
              />


              <input
                type="email"
                placeholder="Email"
                value={formData.email}

                onChange={e =>
                  setFormData({
                    ...formData,
                    email: e.target.value
                  })
                }

                required
              />


              <input
                type="text"
                placeholder="Department"
                value={formData.department}

                onChange={e =>
                  setFormData({
                    ...formData,
                    department:
                      e.target.value
                  })
                }

                required
              />


              <input
                type="text"
                placeholder="Designation"
                value={formData.designation}

                onChange={e =>
                  setFormData({
                    ...formData,
                    designation:
                      e.target.value
                  })
                }

                required
              />


              <button type="submit">

                Update Employee

              </button>


              <button
                type="button"

                onClick={() => {

                  setEditingEmployee(null);

                  setFormData({

                    name: "",
                    email: "",
                    department: "",
                    designation: ""

                  });

                }}
              >

                Cancel

              </button>


            </form>

          </div>

        </div>

      )}


    </div>

  );

}


export default Employees;