import "./Alerts.css";


function Alerts() {


  const alerts = [

    {
      id:1,
      employee:"Ali Khan",
      title:"Agent Offline",
      message:"Employee agent is not running",
      type:"Offline",
      status:"Unread",
      time:"10:30 AM"
    },


    {
      id:2,
      employee:"Sara Khan",
      title:"Low Productivity",
      message:"Productivity dropped below 40%",
      type:"Productivity",
      status:"Unread",
      time:"11:15 AM"
    },


    {
      id:3,
      employee:"Ahmed Ali",
      title:"Long Idle Time",
      message:"Employee idle for 30 minutes",
      type:"Idle",
      status:"Read",
      time:"12:00 PM"
    }


  ];



  return (

    <div className="alerts-page">


      <h1>Alerts</h1>

      <p>
        Monitor employee activities and system alerts
      </p>



      <div className="alerts-card">


        <table>


          <thead>

            <tr>

              <th>ID</th>

              <th>Employee</th>

              <th>Title</th>

              <th>Message</th>

              <th>Type</th>

              <th>Status</th>

              <th>Time</th>


            </tr>

          </thead>



          <tbody>


          {
            alerts.map(alert => (

              <tr key={alert.id}>


                <td>{alert.id}</td>


                <td>{alert.employee}</td>


                <td>{alert.title}</td>


                <td>{alert.message}</td>


                <td>

                  <span className="type-badge">

                    {alert.type}

                  </span>

                </td>



                <td>

                  <span className={`alert-status ${alert.status.toLowerCase()}`}>

                    {alert.status}

                  </span>

                </td>


                <td>{alert.time}</td>


              </tr>

            ))
          }


          </tbody>


        </table>


      </div>


    </div>

  );


}


export default Alerts;