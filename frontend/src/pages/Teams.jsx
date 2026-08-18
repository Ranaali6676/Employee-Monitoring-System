import { useEffect, useState } from "react";
import "./Teams.css";


function Teams() {


  const [teams, setTeams] = useState([]);



  const fetchTeams = () => {


    fetch("http://52.34.186.101:8000/employees/")

      .then(res => res.json())

      .then(data => {


        const grouped = {};


        data.forEach(employee => {


          const department = employee.department || "No Department";


          if(!grouped[department]){

            grouped[department] = [];

          }


          grouped[department].push(employee);


        });



        setTeams(Object.entries(grouped));


      });


  };



  useEffect(() => {

    fetchTeams();

  }, []);




  return (

    <div className="teams-page">


      <h1>Teams</h1>

      <p>
        Manage employees by departments and teams.
      </p>



      <div className="teams-container">


      {
        teams.map(([department, employees]) => (


          <div className="team-card" key={department}>


            <div className="team-header">

              <h2>
                {department}
              </h2>


              <span>
                {employees.length} Members
              </span>


            </div>




            <table>


              <thead>

                <tr>

                  <th>ID</th>

                  <th>Name</th>

                  <th>Email</th>

                  <th>Designation</th>

                  <th>Status</th>

                </tr>

              </thead>



              <tbody>


              {
                employees.map(employee => (


                  <tr key={employee.id}>


                    <td>
                      {employee.id}
                    </td>


                    <td>
                      {employee.name}
                    </td>


                    <td>
                      {employee.email}
                    </td>


                    <td>
                      {employee.designation}
                    </td>


                    <td>

                      <span className="team-status">

                        {employee.status || "Offline"}

                      </span>


                    </td>


                  </tr>


                ))
              }


              </tbody>


            </table>



          </div>


        ))
      }



      </div>



    </div>

  );

}


export default Teams;