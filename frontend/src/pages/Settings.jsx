import { useState } from "react";
import "./Settings.css";


function Settings() {


  const [settings, setSettings] = useState({

    companyName: "Employee Monitoring System",

    email: "admin@example.com",

    notifications: true,

    screenshotInterval: "10",

    idleTime: "5"

  });



  const handleChange = (e) => {

    const {name, value, type, checked} = e.target;


    setSettings({

      ...settings,

      [name]: type === "checkbox" ? checked : value

    });

  };




  const handleSave = () => {

    alert("Settings saved successfully");

  };



  return (

    <div className="settings-page">


      <h1>Settings</h1>

      <p>
        Manage system configuration and preferences.
      </p>




      <div className="settings-card">


        <h2>General Settings</h2>



        <div className="form-group">


          <label>
            Company Name
          </label>


          <input

            type="text"

            name="companyName"

            value={settings.companyName}

            onChange={handleChange}

          />


        </div>





        <div className="form-group">


          <label>
            Admin Email
          </label>


          <input

            type="email"

            name="email"

            value={settings.email}

            onChange={handleChange}

          />


        </div>





        <div className="form-group">


          <label>
            Screenshot Interval (Minutes)
          </label>


          <input

            type="number"

            name="screenshotInterval"

            value={settings.screenshotInterval}

            onChange={handleChange}

          />


        </div>





        <div className="form-group">


          <label>
            Idle Time Limit (Minutes)
          </label>


          <input

            type="number"

            name="idleTime"

            value={settings.idleTime}

            onChange={handleChange}

          />


        </div>






        <div className="toggle-box">


          <label>

            <input

              type="checkbox"

              name="notifications"

              checked={settings.notifications}

              onChange={handleChange}

            />


            Enable Notifications


          </label>



        </div>





        <button 
          className="save-btn"
          onClick={handleSave}
        >

          Save Settings

        </button>




      </div>


    </div>

  );

}


export default Settings;