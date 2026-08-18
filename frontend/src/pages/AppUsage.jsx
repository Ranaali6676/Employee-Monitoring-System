import { useEffect, useState } from "react";
import "./AppUsage.css";


const API_URL = "http://52.34.186.101:8000";


function AppUsage() {


  const [usage, setUsage] = useState([]);

  const [loading, setLoading] = useState(true);



  useEffect(() => {


    fetch(`${API_URL}/app-usage/`)

      .then((response) => response.json())

      .then((data) => {

        setUsage(data);

        setLoading(false);

      })

      .catch((error) => {

        console.log(error);

        setLoading(false);

      });


  }, []);



  if (loading) {

    return (

      <div className="app-page">

        <h2>Loading Application Usage...</h2>

      </div>

    );

  }



  return (

    <div className="app-page">


      <div className="app-header">

        <div>

          <h1>
            Application Usage
          </h1>

          <p>
            Monitor employee application activity
          </p>

        </div>


      </div>




      <div className="table-card">


        <table>


          <thead>

            <tr>

              <th>
                Employee
              </th>


              <th>
                Application
              </th>


              <th>
                Window Title
              </th>


              <th>
                Time
              </th>


            </tr>


          </thead>



          <tbody>


          {
            usage.length > 0 ? (

              usage.map((item)=>(


                <tr key={item.id}>


                  <td>

                    {
                      item.employee
                      ?
                      item.employee.name
                      :
                      "Unknown"
                    }

                  </td>


                  <td>

                    {item.application_name}

                  </td>


                  <td>

                    {item.window_title}

                  </td>


                  <td>

                    {
                      item.start_time
                      ?
                      new Date(item.start_time)
                      .toLocaleString()
                      :
                      "-"
                    }

                  </td>


                </tr>


              ))

            ) : (


              <tr>

                <td colSpan="4">

                  No Application Data Found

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


export default AppUsage;