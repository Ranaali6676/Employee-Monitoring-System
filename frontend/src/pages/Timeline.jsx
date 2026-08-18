import { useEffect, useState } from "react";
import "./Timeline.css";

function Timeline(){

    const [timeline,setTimeline] = useState([]);
    const [employees,setEmployees] = useState([]);

    const [employeeId,setEmployeeId] = useState(5);
    const [date,setDate] = useState("");


    // Load Employees
    useEffect(()=>{

        fetch("http://52.34.186.101:8000/employees/")
        .then(res=>res.json())
        .then(data=>{
            setEmployees(data);
        })

    },[]);



    // Load Timeline
    useEffect(()=>{

        let url = 
        `http://52.34.186.101:8000/website-usage/?employee_id=${employeeId}`;


        fetch(url)
        .then(res=>res.json())
        .then(data=>{


            let filtered = data;


if(date){

    filtered = data.filter(item=>{

        let itemDate = new Date(item.start_time)
        .toLocaleDateString("en-CA", {
            timeZone: "Asia/Karachi"
        });


        return itemDate === date;

    });

}


            // Latest 50 entries
            filtered = filtered.slice(0,50);


            setTimeline(filtered);


        })


    },[employeeId,date]);




    return(

        <div className="timeline-page">


            <h2>
                Employee Timeline
            </h2>



            <div className="timeline-filter">


                <select
                value={employeeId}
                onChange={(e)=>setEmployeeId(e.target.value)}
                >

                    {
                        employees.map(emp=>(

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

                type="date"

                value={date}

                onChange={(e)=>setDate(e.target.value)}

                />


            </div>





            <div className="timeline-card">


            {

                timeline.map((item)=>(


                    <div 
                    className="timeline-item"
                    key={item.id}
                    >


                        <div className="dot"></div>



                        <div className="timeline-content">


                            <h3>
                                {item.website}
                            </h3>



                            <p>
                                Category: {item.category}
                            </p>



                            <p>
                                Duration: {item.duration} sec
                            </p>



                            <p>
                                Employee: {item.employee?.name}
                            </p>




                            <small>

                               {new Date(item.start_time).toLocaleString("en-PK", {
                                timeZone: "Asia/Karachi",
                                dateStyle: "medium",
                                timeStyle: "medium"
                            })}


                            </small>


                        </div>


                    </div>


                ))

            }


            </div>



        </div>

    )

}


export default Timeline;