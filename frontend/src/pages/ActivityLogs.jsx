import { useEffect, useState } from "react";
import "./ActivityLogs.css";


function ActivityLogs() {

  const [logs, setLogs] = useState([]);
  const [employees, setEmployees] = useState([]);

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");


  const API_URL = "http://52.34.186.101:8000";



  const fetchLogs = () => {

    fetch(`${API_URL}/activity-logs/`)
      .then(res => res.json())
      .then(data => {
        setLogs(data);
      })
      .catch(err => console.log(err));

  };



  const fetchEmployees = () => {

    fetch(`${API_URL}/employees/`)
      .then(res => res.json())
      .then(data => {
        setEmployees(data);
      })
      .catch(err => console.log(err));

  };



  useEffect(() => {

    fetchLogs();
    fetchEmployees();

  }, []);





  const getEmployeeName = (employeeId) => {

    const employee = employees.find(
      emp => emp.id === Number(employeeId)
    );


    return employee
      ? employee.name
      : "Unknown";

  };





  const handleDelete = (id) => {


    if(window.confirm("Delete this activity log?")) {


      fetch(`${API_URL}/activity-logs/${id}`, {

        method:"DELETE"

      })

      .then(res => res.json())

      .then(() => {

        fetchLogs();

      })

      .catch(err => console.log(err));


    }

  };







  const filteredLogs = logs.filter((log) => {


    const employeeName = getEmployeeName(
      log.employee_id
    );


    const searchText = search.toLowerCase();



    const combinedText = (

      employeeName +
      " " +
      (log.activity || "") +
      " " +
      (log.status || "")

    )
    .toLowerCase();




    const searchMatch =
      combinedText.includes(searchText);



    const statusMatch =

      statusFilter === "All"

      ||

      (log.status || "").toLowerCase()
      ===
      statusFilter.toLowerCase();



    return searchMatch && statusMatch;


  });







  return (

    <div className="activity-page">



      <div className="page-header">

        <div>

          <h1>
            Activity Logs
          </h1>

          <p>
            Monitor employee activities and system events
          </p>


        </div>


      </div>





      <div className="activity-filters">



        <input

          type="text"

          placeholder="Search Employee or Activity..."

          value={search}

          onChange={(e)=>setSearch(e.target.value)}

        />





        <select

          value={statusFilter}

          onChange={(e)=>setStatusFilter(e.target.value)}

        >


          <option value="All">
            All Status
          </option>


          <option value="Active">
            Active
          </option>


          <option value="Idle">
            Idle
          </option>


        </select>



      </div>







      <div className="activity-table-container">


        <table>


          <thead>

            <tr>

              <th>ID</th>

              <th>Employee</th>

              <th>Activity</th>

              <th>Status</th>

              <th>Time</th>

              <th>Duration</th>

              <th>Action</th>


            </tr>


          </thead>





          <tbody>


          {


          filteredLogs.length > 0 ?


          filteredLogs.map(log => (


            <tr key={log.id}>


              <td>
                {log.id}
              </td>



              <td>
                {getEmployeeName(log.employee_id)}
              </td>



              <td>
                {log.activity}
              </td>




              <td>

                <span

                  className={
                    `activity-status ${
                      log.status?.toLowerCase()
                    }`
                  }

                >

                  {log.status}

                </span>


              </td>

              <td>
               {
                 new Date(log.created_at)
                 .toLocaleString()
               }
              </td>


              <td>
                {log.duration} sec
              </td>




              <td>


                <button

                  className="delete-btn"

                  onClick={() => handleDelete(log.id)}

                >

                  Delete

                </button>


              </td>



            </tr>


          ))



          :


          (

            <tr>

              <td colSpan="6">

                No Activity Logs Found

              </td>


            </tr>

          )


          }



          </tbody>


        </table>


      </div>


    </div>

  );


}


export default ActivityLogs;