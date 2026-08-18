import { useEffect, useState } from "react";
import "./Screenshots.css";


const API_URL = "http://52.34.186.101:8000";


function Screenshots() {


const [screenshots,setScreenshots] = useState([]);

const [employees,setEmployees] = useState([]);


const [search,setSearch] = useState("");

const [employeeFilter,setEmployeeFilter] = useState("");

const [dateFilter,setDateFilter] = useState("all");


const [selectedImage,setSelectedImage] = useState(null);

const [timelineEmployee,setTimelineEmployee] = useState("");



// =========================
// FETCH SCREENSHOTS
// =========================


const fetchScreenshots = async()=>{


try{


const response = await fetch(
`${API_URL}/screenshots`
);


const data = await response.json();


setScreenshots(data);


}
catch(error){

console.log(
"Screenshot fetch error",
error
);

}


};






// =========================
// FETCH EMPLOYEES
// =========================


const fetchEmployees = async()=>{


try{


const response = await fetch(
`${API_URL}/employees`
);


const data = await response.json();


setEmployees(data);


}
catch(error){

console.log(
"Employee fetch error",
error
);


}


};







// =========================
// AUTO REFRESH
// =========================


useEffect(()=>{


fetchScreenshots();

fetchEmployees();



const interval = setInterval(()=>{


fetchScreenshots();


},30000);




return ()=>clearInterval(interval);



},[]);



// =========================
// DELETE SCREENSHOT
// =========================


const deleteScreenshot = async(id)=>{


try{


await fetch(

`${API_URL}/screenshots/${id}`,

{

method:"DELETE"

}

);



fetchScreenshots();


}
catch(error){

console.log(error);

}


};









// =========================
// EMPLOYEE STATUS
// =========================


const getEmployeeStatus = (employeeId)=>{


const employee = employees.find(

(emp)=>emp.id === employeeId

);



if(!employee)

return "Offline";



return employee.status || "Offline";


};









// =========================
// FILTER DATA
// =========================


const filteredScreenshots = screenshots.filter(
(item)=>{

const name =
item.employee?.name
?.toLowerCase() || "";

const searchMatch =
name.includes(
search.toLowerCase()
);




const employeeMatch =
employeeFilter === "" ||
item.employee_id == employeeFilter;




let dateMatch = true;



const screenshotDate =
new Date(item.captured_at);



const today =
new Date();




if(dateFilter==="today"){


dateMatch =

screenshotDate.getDate()
===
today.getDate()

&&

screenshotDate.getMonth()
===
today.getMonth()

&&

screenshotDate.getFullYear()
===
today.getFullYear();



}






if(dateFilter==="week"){


const weekAgo =
new Date();


weekAgo.setDate(
today.getDate()-7
);



dateMatch =
screenshotDate >= weekAgo;



}





return (

searchMatch
&&
employeeMatch
&&
dateMatch

);



}

);
const timelineScreenshots = screenshots.filter(
(item)=>
timelineEmployee === "" ||
item.employee_id == timelineEmployee
);









// =========================
// STATS
// =========================


const totalScreenshots =
screenshots.length;



const activeEmployees =
employees.filter(
(emp)=>emp.status === "Online"
).length;


const todayCaptures =
screenshots.filter((item)=>{


const date =
new Date(item.captured_at);


const today =
new Date();



return (

date.getDate()
===
today.getDate()

&&

date.getMonth()
===
today.getMonth()

&&

date.getFullYear()
===
today.getFullYear()

);


}).length;

return (

<div className="screenshots-page">


<h1>
Screenshots
</h1>


<p>
Monitor employee screenshots captured by the system.
</p>





{/* =========================
 STATS
========================= */}


<div className="stats-container">


<div className="stat-card">

<h2>
{totalScreenshots}
</h2>

<p>
Total Screenshots
</p>

</div>




<div className="stat-card">

<h2>
{activeEmployees}
</h2>

<p>
Active Employees
</p>

</div>




<div className="stat-card">

<h2>
{todayCaptures}
</h2>

<p>
Today Captures
</p>

</div>



</div>



{/* =========================
 SEARCH
========================= */}



<input

className="search-box"

placeholder="Search Employee..."

value={search}

onChange={(e)=>
setSearch(e.target.value)
}

/>









{/* =========================
 FILTER BAR
========================= */}



<div className="filter-bar">



<select

value={employeeFilter}

onChange={(e)=>
setEmployeeFilter(e.target.value)
}

>


<option value="">
All Employees
</option>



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







<select

value={dateFilter}

onChange={(e)=>
setDateFilter(e.target.value)
}

>


<option value="all">
All Time
</option>


<option value="today">
Today
</option>


<option value="week">
Last 7 Days
</option>



</select>








<button

onClick={()=>{


setSearch("");

setEmployeeFilter("");

setDateFilter("all");


}}

>

Clear Filters

</button>



</div>









{/* =========================
 SCREENSHOT GRID
========================= */}



<div className="screenshots-grid">



{

filteredScreenshots.map((shot)=>(



<div

className="screenshot-card"

key={shot.id}

>





<div className="image-wrapper">



<img

src={`${API_URL}/${shot.image_path}`}


onClick={()=>


setSelectedImage(
`${API_URL}/${shot.image_path}`
)


}


/>





<span className="time-badge">


{

new Date(
shot.captured_at
)
.toLocaleTimeString()

}


</span>




</div>








<div className="screenshot-info">





<div className="employee-header">


<h3>

{shot.employee?.name}

</h3>





<span

className={

getEmployeeStatus(
shot.employee_id
)
===
"Online"

?

"online-status"

:

"offline-status"

}

>


{

getEmployeeStatus(
shot.employee_id
)

}


</span>



</div>








<p>

Employee ID :
{shot.employee_id}

</p>






<p>

📅

{

new Date(
shot.captured_at
)
.toLocaleString()

}


</p>


<button

onClick={()=>
deleteScreenshot(shot.id)
}

>

Delete

</button>





</div>




</div>



))


}



</div>









{/* =========================
 IMAGE MODAL
========================= */}



{

selectedImage &&


<div

className="image-modal"

onClick={()=>setSelectedImage(null)}

>


<img

src={selectedImage}

/>


</div>



}

</div>

);

}

export default Screenshots;