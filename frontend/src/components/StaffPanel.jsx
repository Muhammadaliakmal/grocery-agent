import { useEffect, useState } from 'react'
import {
  fetchLogSummary,
  fetchRecentLogs,
  fetchStaffOverview,
} from '../api'

const SUMMARY_ITEMS = [
  ['messages_in', 'Messages in'],
  ['messages_out', 'Messages out'],
  ['tool_calls', 'Tool calls'],
  ['tool_errors', 'Tool errors'],
  ['blocked', 'Blocked'],
  ['refunds_approved', 'Refunds approved'],
  ['refunds_rejected', 'Refunds rejected'],
  ['errors', 'Errors'],
]

function formatReason(value) {
  return String(value || '').replaceAll('_', ' ')
}

async function fetchAll(getToken) {
  const [summaryData, recentData, overviewData] = await Promise.all([
    fetchLogSummary(getToken),
    fetchRecentLogs(20, getToken),
    fetchStaffOverview(getToken),
  ])
  return {
    summary: summaryData,
    recent: recentData.lines || [],
    overview: overviewData,
  }
}

function StaffPanel({ open, refreshKey, onClose, getToken = null }) {
  const [summary, setSummary] = useState(null)
  const [recent, setRecent] = useState([])
  const [overview, setOverview] = useState({ tickets: [], refunds: [] })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!open) {
      return undefined
    }
    let active = true
    fetchAll(getToken)
      .then((data) => {
        if (!active) {
          return
        }
        setSummary(data.summary)
        setRecent(data.recent)
        setOverview(data.overview)
        setError('')
      })
      .catch((err) => {
        if (active) {
          setError(err.message || 'Could not load the staff panel.')
        }
      })
    return () => {
      active = false
    }
  }, [open, refreshKey, getToken])

  useEffect(() => {
    if (!open) return undefined
    function closeOnEscape(event) {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [open, onClose])

  async function refresh() {
    setLoading(true)
    setError('')
    try {
      const data = await fetchAll(getToken)
      setSummary(data.summary)
      setRecent(data.recent)
      setOverview(data.overview)
    } catch (err) {
      setError(err.message || 'Could not load the staff panel.')
    } finally {
      setLoading(false)
    }
  }

  if (!open) {
    return null
  }

  return (
    <aside className="staff-panel" aria-label="Staff panel" aria-busy={loading}>
      <div className="staff-head">
        <div>
          <h2>Staff panel</h2>
          <p>Logs, tickets and refunds from this run</p>
        </div>
        <button
          type="button"
          className="icon-btn"
          onClick={onClose}
          aria-label="Close staff panel"
        >
          ×
        </button>
      </div>

      <div className="staff-toolbar">
        <button
          type="button"
          className="btn small"
          onClick={refresh}
          disabled={loading}
        >
          {loading ? 'Refreshing…' : 'Refresh'}
        </button>
      </div>

      {error && (
        <p className="staff-error" role="alert">
          {error}
        </p>
      )}

      <section className="staff-section" aria-live="polite">
        <h3>Log summary</h3>
        {summary ? (
          <dl className="summary-grid">
            {SUMMARY_ITEMS.map(([key, label]) => (
              <div className="summary-item" key={key}>
                <dt>{label}</dt>
                <dd>{summary[key] ?? 0}</dd>
              </div>
            ))}
          </dl>
        ) : (
          <p className="staff-empty">{loading ? 'Loading…' : 'Loading summary…'}</p>
        )}
      </section>

      <section className="staff-section">
        <h3>
          Tickets <span className="count-pill">{overview.tickets.length}</span>
        </h3>
        {overview.tickets.length === 0 ? (
          <p className="staff-empty">No tickets yet.</p>
        ) : (
          <ul className="record-list">
            {overview.tickets.map((ticket) => (
              <li className="record" key={ticket.ticket_id}>
                <div className="record-head">
                  <span className="record-id">{ticket.ticket_id}</span>
                  <span className={`priority priority-${ticket.priority}`}>
                    {ticket.priority}
                  </span>
                </div>
                <p className="record-title">{ticket.summary}</p>
                <p className="record-meta">
                  {formatReason(ticket.category)}
                  {ticket.order_id ? ` · ${ticket.order_id}` : ''}
                </p>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="staff-section">
        <h3>
          Refunds <span className="count-pill">{overview.refunds.length}</span>
        </h3>
        {overview.refunds.length === 0 ? (
          <p className="staff-empty">No refunds issued yet.</p>
        ) : (
          <ul className="record-list">
            {overview.refunds.map((refund) => (
              <li className="record" key={refund.refund_id}>
                <div className="record-head">
                  <span className="record-id">{refund.refund_id}</span>
                  <span className="record-amount">
                    Rs {Number(refund.amount).toLocaleString('en-PK')}
                  </span>
                </div>
                <p className="record-title">
                  {refund.order_id} · {refund.sku}
                </p>
                <p className="record-meta">{formatReason(refund.reason)}</p>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="staff-section">
        <h3>Recent log lines</h3>
        {recent.length === 0 ? (
          <p className="staff-empty">No log entries yet.</p>
        ) : (
          <ol className="log-lines">
            {recent.map((line, index) => (
              <li key={`${index}-${line.slice(0, 24)}`}>{line}</li>
            ))}
          </ol>
        )}
      </section>
    </aside>
  )
}

export default StaffPanel
