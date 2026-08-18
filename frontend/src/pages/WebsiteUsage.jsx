import { useEffect, useMemo, useState } from "react";
import "./WebsiteUsage.css";

const API_URL = "http://52.34.186.101:8000";

function WebsiteUsage() {

  const [websites, setWebsites] = useState([]);
  const [employees, setEmployees] = useState([]);

  const [selectedEmployee, setSelectedEmployee] = useState("");

  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");



  // Fetch Employees
const fetchEmployees = () => {

  fetch(`${API_URL}/employees/`)
    .then((response) => response.json())
    .then((data) => {

      console.log("Employees Data:", data);

      setEmployees(data);

    })
    .catch((error) => {

      console.error("Employee fetch error:", error);

    });

};


  // Fetch Website Usage
  const fetchWebsiteUsage = () => {


    let url = `${API_URL}/website-usage/`;


    if (selectedEmployee) {

      url = `${API_URL}/website-usage/employee/${selectedEmployee}`;

    }



    fetch(url)
      .then((response) => {

        if (!response.ok) {

          throw new Error("Failed to fetch website usage");

        }

        return response.json();

      })

      .then((data) => {

        setWebsites(data);
        setLoading(false);

      })

      .catch((error) => {

        console.error(error);
        setLoading(false);

      });

  };




useEffect(() => {

  console.log("WebsiteUsage Loaded");

  fetchEmployees();

}, []);



  useEffect(() => {

    fetchWebsiteUsage();


  const interval = setInterval(
    fetchWebsiteUsage,
    60000
  );

    return () => clearInterval(interval);


  }, [selectedEmployee]);





  const filteredWebsites = useMemo(() => {


    return websites.filter((item) => {


      const keyword = search.toLowerCase();


      return (

        item.employee?.name?.toLowerCase().includes(keyword) ||

        item.website?.toLowerCase().includes(keyword) ||

        item.page_title?.toLowerCase().includes(keyword) ||

        item.browser?.toLowerCase().includes(keyword)

      );


    });


  }, [websites, search]);




  const totalRecords = websites.length;



  const totalEmployees = new Set(

    websites.map(
      (item) => item.employee?.name
    )

  ).size;



  const uniqueWebsites = new Set(

    websites.map(
      (item) => item.website
    )

  ).size;




  if (loading) {

    return (

      <div className="website-page">

        <h2>Loading Website Usage...</h2>

      </div>

    );

  }





  return (

    <div className="website-page">


      <div className="website-header">


        <div>

          <h1>Website Usage</h1>

          <p>
            Monitor employee browsing activity in real time.
          </p>


        </div>



        <button

          className="refresh-btn"

          onClick={fetchWebsiteUsage}

        >

          Refresh

        </button>


      </div>





      <div className="toolbar">


        <select

          value={selectedEmployee}

          onChange={(e) => {

            setSelectedEmployee(e.target.value);

          }}

        >

          <option value="">
            All Employees
          </option>


          {

            employees.map((emp) => (

              <option

                key={emp.id}

                value={emp.id}

              >

                {emp.name}

              </option>


            ))

          }


        </select>




        <input

          type="text"

          placeholder="Search employee, website or browser..."

          value={search}

          onChange={(e) =>
            setSearch(e.target.value)
          }

        />


      </div>






      <div className="stats-grid">


        <div className="stat-card">

          <h2>{totalRecords}</h2>

          <p>Total Records</p>

        </div>



        <div className="stat-card">

          <h2>{totalEmployees}</h2>

          <p>Employees</p>

        </div>



        <div className="stat-card">

          <h2>{uniqueWebsites}</h2>

          <p>Unique Websites</p>

        </div>


      </div>







      <div className="table-card">


        <table className="website-table">


          <thead>

            <tr>

              <th>Employee</th>

              <th>Website</th>

              <th>Page Title</th>

              <th>Browser</th>

              <th>Category</th>

              <th>Duration</th>

              <th>Visited</th>


            </tr>


          </thead>




          <tbody>


            {

              filteredWebsites.length > 0 ? (


              filteredWebsites.map((item) =>  (


                  <tr key={item.id}>


                    <td>

                      {item.employee?.name || "Unknown"}

                    </td>


                    <td>

                      {item.website}

                    </td>


                    <td>

                      {item.page_title}

                    </td>


                    <td>

  {item.browser}

</td>

<td>

  <span
    className={
      item.category === "Productive"
        ? "status-active"
        : item.category === "Neutral"
        ? "status-idle"
        : "status-offline"
    }
  >
    {item.category}
  </span>

</td>

<td>

  {item.duration} sec

</td>

<td>

  {new Date(item.start_time).toLocaleString()}

</td>


                  </tr>


                ))


              ) : (


                <tr>

                  <td
                    colSpan="6"
                    className="no-data"
                  >

                    No Website Usage Found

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


export default WebsiteUsage;