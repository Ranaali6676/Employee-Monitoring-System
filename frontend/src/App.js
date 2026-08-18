import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";

import Navbar from "./components/Navbar";
import Sidebar from "./components/Sidebar";

import Login from "./pages/Login";

import Dashboard from "./pages/Dashboard";
import Employees from "./pages/Employees";
import Attendance from "./pages/Attendance";
import ActivityLogs from "./pages/ActivityLogs";
import Screenshots from "./pages/Screenshots";
import AppUsage from "./pages/AppUsage";
import WebsiteUsage from "./pages/WebsiteUsage";
import Productivity from "./pages/Productivity";
import Reports from "./pages/Reports";
import Alerts from "./pages/Alerts";
import Teams from "./pages/Teams";
import Settings from "./pages/Settings";
import EmployeeDetails from "./pages/EmployeeDetails";
import Timeline from "./pages/Timeline";

import "./App.css";

function ProtectedLayout() {
const token = localStorage.getItem("access_token");

if (!token) {
return <Navigate to="/login" replace />;
}

return (
<> <Navbar />

  <div className="main-container">

    <Sidebar />

    <main className="content">

      <Routes>

        <Route path="/" element={<Dashboard />} />

        <Route path="/dashboard" element={<Dashboard />} />

        <Route path="/employees" element={<Employees />} />

        <Route
          path="/employees/:id"
          element={<EmployeeDetails />}
        />

        <Route
          path="/attendance"
          element={<Attendance />}
        />

        <Route
          path="/activity"
          element={<ActivityLogs />}
        />

        <Route
          path="/screenshots"
          element={<Screenshots />}
        />

        <Route
          path="/apps"
          element={<AppUsage />}
        />

        <Route
          path="/websites"
          element={<WebsiteUsage />}
        />

        <Route
          path="/productivity"
          element={<Productivity />}
        />

        <Route
          path="/reports"
          element={<Reports />}
        />

        <Route
          path="/alerts"
          element={<Alerts />}
        />

        <Route
          path="/teams"
          element={<Teams />}
        />

        <Route
          path="/settings"
          element={<Settings />}
        />

        <Route
          path="/timeline"
          element={<Timeline />}
        />

        <Route
          path="*"
          element={<Navigate to="/" replace />}
        />

      </Routes>

    </main>

  </div>
</>
);
}

function App() {

return ( <BrowserRouter>

  <Routes>

    {/* Login page */}
    <Route
      path="/login"
      element={<Login />}
    />

    {/* Protected application */}
    <Route
      path="/*"
      element={<ProtectedLayout />}
    />

  </Routes>

</BrowserRouter>


);
}

export default App;
