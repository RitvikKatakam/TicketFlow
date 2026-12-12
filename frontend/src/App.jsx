import { Routes, Route, Navigate, NavLink } from "react-router-dom";
import { useAuth } from "./auth.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import TicketDetail from "./pages/TicketDetail.jsx";
import NewTicket from "./pages/NewTicket.jsx";
import Login from "./pages/Login.jsx";

function Layout({ children }) {
  const { user, logout } = useAuth();
  return (
    <>
      <header className="topbar">
        <div className="brand">Support Desk</div>
        <nav>
          <NavLink to="/" end>{user.role === "agent" ? "All tickets" : "My tickets"}</NavLink>
          <NavLink to="/tickets/new">New ticket</NavLink>
        </nav>
        <div className="who">
          <span>
            {user.name} <em className="role">{user.role}</em>
          </span>
          <button className="btn ghost" onClick={logout}>Sign out</button>
        </div>
      </header>
      <main className="page">{children}</main>
    </>
  );
}

function Protected({ children }) {
  const { user } = useAuth();
  return user ? <Layout>{children}</Layout> : <Navigate to="/login" replace />;
}

export default function App() {
  const { user } = useAuth();
  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/" replace /> : <Login />} />
      <Route path="/" element={<Protected><Dashboard /></Protected>} />
      <Route path="/tickets/new" element={<Protected><NewTicket /></Protected>} />
      <Route path="/tickets/:id" element={<Protected><TicketDetail /></Protected>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
