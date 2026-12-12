import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { PriorityBadge, StatusBadge } from "../components/Badges.jsx";
import { STATUSES, PRIORITIES, CATEGORIES, fmtDate, ticketId } from "../constants.js";

function useDebounced(value, ms) {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}

function Bars({ title, data, order }) {
  const keys = order.filter((k) => data?.[k] != null);
  const max = Math.max(1, ...keys.map((k) => data[k]));
  return (
    <div className="card stat">
      <h3>{title}</h3>
      {keys.map((k) => (
        <div className="bar-row" key={k}>
          <span>{k}</span>
          <div className="bar"><div style={{ width: `${(data[k] / max) * 100}%` }} /></div>
          <b>{data[k]}</b>
        </div>
      ))}
    </div>
  );
}

export default function Dashboard() {
  const { isAgent } = useAuth();
  const [filters, setFilters] = useState({ q: "", status: "", priority: "", category: "", assignee: "" });
  const [page, setPage] = useState(1);
  const [data, setData] = useState({ tickets: [], total: 0, pages: 1 });
  const [agents, setAgents] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const q = useDebounced(filters.q, 300);
  const setFilter = (k) => (e) => {
    setFilters((f) => ({ ...f, [k]: e.target.value }));
    setPage(1);
  };
  const hasFilters = Object.values(filters).some(Boolean);

  useEffect(() => {
    if (isAgent) api.agents().then(setAgents).catch(() => {});
    api.stats().then(setStats).catch(() => {});
  }, [isAgent]);

  useEffect(() => {
    let stale = false;
    setLoading(true);
    api
      .listTickets({ ...filters, q, page, limit: 10 })
      .then((d) => !stale && (setData(d), setError("")))
      .catch((e) => !stale && setError(e.message))
      .finally(() => !stale && setLoading(false));
    return () => { stale = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q, filters.status, filters.priority, filters.category, filters.assignee, page]);

  return (
    <>
      <div className="page-head">
        <h1>{isAgent ? "All tickets" : "My tickets"}</h1>
        <Link to="/tickets/new" className="btn primary">New ticket</Link>
      </div>

      {stats && (
        <div className="stats">
          <Bars title="By status" data={stats.byStatus} order={STATUSES} />
          <Bars title="By category" data={stats.byCategory} order={CATEGORIES} />
        </div>
      )}

      <div className="filters card">
        <input type="search" placeholder="Search title, customer or email" value={filters.q} onChange={setFilter("q")} />
        <select value={filters.status} onChange={setFilter("status")} aria-label="Status">
          <option value="">Any status</option>
          {STATUSES.map((s) => <option key={s}>{s}</option>)}
        </select>
        <select value={filters.priority} onChange={setFilter("priority")} aria-label="Priority">
          <option value="">Any priority</option>
          {PRIORITIES.map((s) => <option key={s}>{s}</option>)}
        </select>
        <select value={filters.category} onChange={setFilter("category")} aria-label="Category">
          <option value="">Any category</option>
          {CATEGORIES.map((s) => <option key={s}>{s}</option>)}
        </select>
        {isAgent && (
          <select value={filters.assignee} onChange={setFilter("assignee")} aria-label="Assignee">
            <option value="">Any assignee</option>
            <option value="unassigned">Unassigned</option>
            {agents.map((a) => <option key={a.id ?? a._id} value={a.id ?? a._id}>{a.name}</option>)}
          </select>
        )}
        {hasFilters && (
          <button className="btn ghost" onClick={() => { setFilters({ q: "", status: "", priority: "", category: "", assignee: "" }); setPage(1); }}>
            Clear
          </button>
        )}
      </div>

      {error && <div className="error" role="alert">{error}</div>}

      <div className="card table-wrap">
        <table>
          <thead>
            <tr>
              <th>Ticket</th>
              <th>Customer</th>
              <th>Priority</th>
              <th>Status</th>
              <th>Category</th>
              <th>Assignee</th>
              <th>Created</th>
            </tr>
          </thead>
          <tbody>
            {data.tickets.map((t) => (
              <tr key={ticketId(t)} className={loading ? "dim" : ""}>
                <td><Link to={`/tickets/${ticketId(t)}`} className="title-link">{t.title}</Link></td>
                <td>{t.customerName}<div className="muted small">{t.customerEmail}</div></td>
                <td><PriorityBadge value={t.priority} /></td>
                <td><StatusBadge value={t.status} /></td>
                <td>{t.category}</td>
                <td>{t.assignedTo?.name || <span className="muted">Unassigned</span>}</td>
                <td className="nowrap">{fmtDate(t.createdAt)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {!loading && data.tickets.length === 0 && (
          <div className="empty">
            {hasFilters ? "No tickets match these filters. Try clearing one." : "No tickets yet. Create the first one."}
          </div>
        )}
        {loading && data.tickets.length === 0 && <div className="empty">Loading tickets…</div>}
      </div>

      <div className="pager">
        <span className="muted">{data.total} ticket{data.total === 1 ? "" : "s"}</span>
        <div>
          <button className="btn ghost" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</button>
          <span className="page-num">Page {page} of {data.pages || 1}</span>
          <button className="btn ghost" disabled={page >= (data.pages || 1)} onClick={() => setPage((p) => p + 1)}>Next</button>
        </div>
      </div>
    </>
  );
}
