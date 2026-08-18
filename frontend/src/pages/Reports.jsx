import React, { useEffect, useState } from "react";
import "./Reports.css";

const API_URL = "http://52.34.186.101:8000";


function Reports() {

  const [employees, setEmployees] = useState([]);
  const [selectedEmployee, setSelectedEmployee] = useState("");
  const [report, setReport] = useState(null);


  useEffect(() => {

    fetch(`${API_URL}/employees/`)
      .then(res => res.json())
      .then(data => setEmployees(data))
      .catch(console.error);

  }, []);



  const loadReport = () => {

    if(!selectedEmployee) return;


    fetch(
      `${API_URL}/reports/employee/${selectedEmployee}`
    )
    .then(res => res.json())
    .then(data => setReport(data))
    .catch(console.error);

  };



  const downloadCSV = () => {

    window.open(
      `${API_URL}/reports/export/csv/${selectedEmployee}`,
      "_blank"
    );

  };



  const downloadPDF = () => {

    window.open(
      `${API_URL}/reports/export/pdf/${selectedEmployee}`,
      "_blank"
    );

  };



  return (

    <div className="reports-page">


      <div className="reports-header">

        <h1>
          Reports
        </h1>

        <p>
          Employee monitoring analytics and reports
        </p>

      </div>



      <div className="report-filter">


        <select
          value={selectedEmployee}
          onChange={
            e => setSelectedEmployee(e.target.value)
          }
        >

          <option value="">
            Select Employee
          </option>


          {
            employees.map(emp => (

              <option
                key={emp.id}
                value={emp.id}
              >

                {emp.name}

              </option>

            ))
          }


        </select>



        <button
          onClick={loadReport}
        >
          View Report
        </button>



        <button
          className="csv-btn"
          onClick={downloadCSV}
        >
          Download CSV
        </button>



        <button
          className="pdf-btn"
          onClick={downloadPDF}
        >
          Download PDF
        </button>


      </div>




      {
        report && (

          <div className="report-content">


            <h2>
              {report.name}
            </h2>



            <div className="report-cards">


              <div className="report-card">
                <h3>
                  Attendance
                </h3>
                <span>
                  {report.attendance_records}
                </span>
              </div>



              <div className="report-card">
                <h3>
                  Activity Logs
                </h3>
                <span>
                  {report.activity_logs}
                </span>
              </div>



              <div className="report-card">
                <h3>
                  Screenshots
                </h3>
                <span>
                  {report.screenshots}
                </span>
              </div>



              <div className="report-card">
                <h3>
                  Applications
                </h3>
                <span>
                  {report.applications_used}
                </span>
              </div>



              <div className="report-card">
                <h3>
                  Websites
                </h3>
                <span>
                  {report.websites_visited}
                </span>
              </div>


            </div>


          </div>

        )
      }


    </div>

  );

}


export default Reports;