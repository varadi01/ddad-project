import { useEffect, useState } from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:5000/api";

const DECISION_OPTIONS = ["Confirmed", "FalsePositive", "NeedsMoreInfo"];
const REASON_OPTIONS = ["HEIGHT_WITHOUT_CETIFICATE", "CREW_OVERBOOKED"];

function getSeverityClass(severity) {
  const s = (severity || "").toLowerCase();
  if (s === "high" || s === "critical") return "badge badge-danger";
  if (s === "medium") return "badge badge-warning";
  return "badge badge-neutral";
}

function getStatusClass(status) {
  const s = (status || "").toLowerCase();
  if (s === "resolved") return "badge badge-success";
  if (s === "inreview" || s === "in review") return "badge badge-info";
  return "badge badge-neutral";
}

export default function App() {
  const [cases, setCases] = useState([]);
  const [filters, setFilters] = useState({ statuses: [], severities: [] });

  const [statusFilter, setStatusFilter] = useState("All");
  const [severityFilter, setSeverityFilter] = useState("All");
  const [searchTerm, setSearchTerm] = useState("");

  const [selectedId, setSelectedId] = useState(null);
  const [activeCase, setActiveCase] = useState(null);

  const [decision, setDecision] = useState("");
  const [notes, setNotes] = useState("");
  const [reasonCode, setReasonCode] = useState("");
  const [saving, setSaving] = useState(false);
  const [saveMessage, setSaveMessage] = useState({ type: "", text: "" });

  useEffect(() => {
    fetch(`${API_URL}/filters`)
      .then((res) => res.json())
      .then(setFilters)
      .catch(console.error);
  }, []);

  const fetchCases = () => {
    const params = new URLSearchParams({
      status: statusFilter,
      severity: severityFilter,
      search: searchTerm,
    });
    fetch(`${API_URL}/cases?${params.toString()}`)
      .then((res) => res.json())
      .then((data) => {
        setCases(data);
        if (!selectedId && data.length > 0) {
          setSelectedId(data[0].CaseID);
        }
      })
      .catch(console.error);
  };

  useEffect(() => {
    fetchCases();
  }, [statusFilter, severityFilter, searchTerm]);

  const openDetail = (item) => {
    setSelectedId(item.CaseID);
    setActiveCase(item);
    setDecision(item.ReviewDecision || "");
    setNotes(item.Notes || "");
    setReasonCode(item.ReasonCodes || "");
    setSaveMessage({ type: "", text: "" });
  };

  const handleUpdate = async (extraFields = {}) => {
    if (!activeCase) return;
    setSaving(true);
    setSaveMessage({ type: "", text: "" });

    const payload = {
      ReviewDecision: decision,
      Notes: notes,
      ReasonCodes: reasonCode,
      ...extraFields,
    };

    try {
      const res = await fetch(`${API_URL}/cases/${activeCase.CaseID}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) throw new Error("Hiba a mentés során");
      const updated = await res.json();
      setActiveCase(updated);
      setCases((prev) =>
        prev.map((c) => (c.CaseID === updated.CaseID ? updated : c))
      );
      setSaveMessage({ type: "ok", text: "Changes are stored in database." });
    } catch (err) {
      setSaveMessage({ type: "err", text: "Error: " + err.message });
    } finally {
      setSaving(false);
    }
  };

  if (activeCase) {
    const isResolved = activeCase.Status === "Resolved";

    return (
      <div className="app-shell">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="btn btn-ghost"
              onClick={() => {
                setActiveCase(null);
                fetchCases();
              }}
            >
              ← Back to Browse
            </button>
            <div className="detail-heading">
              <h1>{activeCase.CaseID}</h1>
              <span className={getStatusClass(activeCase.Status)}>
                {activeCase.Status}
              </span>
              <span className={getSeverityClass(activeCase.Severity)}>
                {activeCase.Severity}
              </span>
            </div>
          </div>
          <div className="approval-pill">
            Approval: <strong>{activeCase.ApprovalStatus || "Pending"}</strong>
          </div>
        </header>

        <main className="detail-layout">
          {/* Bal kártya: ügy részletei */}
          <section className="card">
            <div className="card-header">
              <h2>Case Details</h2>
              <span className="risk-chip">
                RiskScore: <strong>{activeCase.RiskScore || "–"}</strong>
              </span>
            </div>
            <div className="detail-list">
              <div className="detail-item">
                <span className="detail-label">SiteName</span>
                <span className="detail-value">{activeCase.SiteName}</span>
              </div>
              <div className="detail-item">
                <span className="detail-label">CrewName</span>
                <span className="detail-value">{activeCase.CrewName}</span>
              </div>
              <div className="detail-item">
                <span className="detail-label">WorkDate</span>
                <span className="detail-value">{activeCase.WorkDate}</span>
              </div>
              <div className="detail-item">
                <span className="detail-label">PlannedHours</span>
                <span className="detail-value">{activeCase.PlannedHours}</span>
              </div>
              <div className="detail-item">
                <span className="detail-label">Task_type</span>
                <span className="detail-value mono">{activeCase.Task_type}</span>
              </div>
              <div className="detail-item">
                <span className="detail-label">Status</span>
                <span className="detail-value">{activeCase.Status}</span>
              </div>
              <div className="detail-item">
                <span className="detail-label">Severity</span>
                <span className="detail-value">{activeCase.Severity}</span>
              </div>
            </div>
          </section>

          {/* Jobb kártya: szerkeszthető review űrlap */}
          <section className="card">
            <div className="card-header">
              <h2>Review Decision &amp; Notes</h2>
            </div>

            <div className="form-stack">
              <div className="field">
                <label htmlFor="decision">ReviewDecision</label>
                <select
                  id="decision"
                  className="control"
                  value={decision}
                  onChange={(e) => setDecision(e.target.value)}
                >
                  <option value="">Select decision...</option>
                  {DECISION_OPTIONS.map((opt) => (
                    <option key={opt} value={opt}>
                      {opt}
                    </option>
                  ))}
                </select>
              </div>

              <div className="field">
                <label htmlFor="notes">Notes</label>
                <textarea
                  id="notes"
                  className="control textarea"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Write your review notes here..."
                  rows={5}
                />
              </div>

              <div className="field">
                <label htmlFor="reason">ReasonCodes</label>
                <select
                  id="reason"
                  className="control"
                  value={reasonCode}
                  onChange={(e) => setReasonCode(e.target.value)}
                >
                  <option value="">Select ReasonCodes...</option>
                  {REASON_OPTIONS.map((opt) => (
                    <option key={opt} value={opt}>
                      {opt}
                    </option>
                  ))}
                </select>
              </div>

              <div className="action-row">
                <button
                  className="btn btn-secondary"
                  disabled={saving || isResolved}
                  onClick={() => handleUpdate({ Status: "InReview" })}
                >
                  Start Review
                </button>
                <button
                  className="btn btn-primary"
                  disabled={saving || isResolved}
                  onClick={() =>
                    handleUpdate({
                      Status: "Resolved",
                      ApprovalStatus:
                        decision === "Reject" ? "Rejected" : "Approved",
                    })
                  }
                >
                  Resolve
                </button>
              </div>

              {saveMessage.text && (
                <div className={`toast toast-${saveMessage.type}`}>
                  {saveMessage.text}
                </div>
              )}
            </div>
          </section>
        </main>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <h1>Case Review</h1>
          <p className="subtitle">{cases.length} records</p>
        </div>
      </header>

      <section className="card filter-card">
        <div className="filter-grid">
          <div className="field">
            <label htmlFor="status-filter">Status</label>
            <select
              id="status-filter"
              className="control"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="All">All statuses</option>
              {filters.statuses.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          <div className="field">
            <label htmlFor="search-case">Search CaseID</label>
            <input
              id="search-case"
              type="text"
              className="control"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>

          <div className="field">
            <label htmlFor="severity-filter">Severity</label>
            <select
              id="severity-filter"
              className="control"
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
            >
              <option value="All">All severities</option>
              {filters.severities.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
        </div>
      </section>

      <section className="card table-card">
        <div className="table-scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th>CaseID</th>
                <th>SiteName</th>
                <th>Severity</th>
                <th>Status</th>
                <th className="align-right">RiskScore</th>
              </tr>
            </thead>
            <tbody>
              {cases.map((item) => (
                <tr
                  key={item.CaseID}
                  className={selectedId === item.CaseID ? "row-selected" : ""}
                  onClick={() => openDetail(item)}
                >
                  <td className="case-id">{item.CaseID}</td>
                  <td>{item.SiteName}</td>
                  <td>
                    <span className={getSeverityClass(item.Severity)}>
                      {item.Severity}
                    </span>
                  </td>
                  <td>
                    <span className={getStatusClass(item.Status)}>
                      {item.Status}
                    </span>
                  </td>
                  <td className="align-right risk-num">{item.RiskScore}</td>
                </tr>
              ))}
              {cases.length === 0 && (
                <tr>
                  <td colSpan={5} className="empty-state">
                    No record matches.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}