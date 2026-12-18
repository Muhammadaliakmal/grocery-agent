import { useState } from 'react'

const FIELD_LABELS = {
  order_id: 'Order',
  sku: 'Item (SKU)',
  reason: 'Reason',
}

function labelFor(key) {
  return FIELD_LABELS[key] || key.replaceAll('_', ' ')
}

function displayValue(value) {
  if (typeof value === 'string') {
    return value.includes('_') ? value.replaceAll('_', ' ') : value
  }
  if (value === null || value === undefined) {
    return '—'
  }
  return JSON.stringify(value)
}

function emptyDecisions(actions) {
  return actions.map(() => ({ type: '', reason: '' }))
}

function ApprovalCard({ actions, busy, onSubmit }) {
  const [decisions, setDecisions] = useState(() => emptyDecisions(actions))
  const ready =
    decisions.length === actions.length && decisions.every((item) => item.type)

  function setType(index, type) {
    setDecisions((previous) =>
      previous.map((item, itemIndex) =>
        itemIndex === index ? { ...item, type } : item,
      ),
    )
  }

  function setReason(index, reason) {
    setDecisions((previous) =>
      previous.map((item, itemIndex) =>
        itemIndex === index ? { ...item, reason } : item,
      ),
    )
  }

  function handleSubmit(event) {
    event.preventDefault()
    if (!ready || busy) {
      return
    }
    const payload = decisions.map((item) =>
      item.type === 'approve'
        ? { type: 'approve' }
        : { type: 'reject', message: item.reason.trim() || 'Rejected by staff' },
    )
    onSubmit(payload)
  }

  return (
    <form className="approval-card" onSubmit={handleSubmit} aria-label="Refund approval">
      <div className="approval-head">
        <span className="approval-badge" aria-hidden="true">
          !
        </span>
        <div>
          <h2>
            {actions.length > 1
              ? `${actions.length} refunds need your approval`
              : 'Refund approval needed'}
          </h2>
          <p>No money moves until you approve. Personal data is masked.</p>
        </div>
      </div>

      <div className="approval-items">
        {actions.map((action, index) => {
          const decision = decisions[index] || { type: '', reason: '' }
          return (
            <div className="approval-item" key={`${action.name}-${index}`}>
              <div className="approval-item-head">
                <span className="approval-tool">{action.name}</span>
                {actions.length > 1 && <span>#{index + 1}</span>}
              </div>
              {action.description && (
                <p className="approval-description">{action.description}</p>
              )}
              <dl className="approval-args">
                {Object.entries(action.args || {}).map(([key, value]) => (
                  <div className="approval-arg" key={key}>
                    <dt>{labelFor(key)}</dt>
                    <dd>{displayValue(value)}</dd>
                  </div>
                ))}
              </dl>

              <div className="decision-row" role="group" aria-label="Decision">
                <button
                  type="button"
                  className={`decision-btn approve ${decision.type === 'approve' ? 'selected' : ''}`}
                  aria-pressed={decision.type === 'approve'}
                  disabled={busy}
                  onClick={() => setType(index, 'approve')}
                >
                  Approve
                </button>
                <button
                  type="button"
                  className={`decision-btn reject ${decision.type === 'reject' ? 'selected' : ''}`}
                  aria-pressed={decision.type === 'reject'}
                  disabled={busy}
                  onClick={() => setType(index, 'reject')}
                >
                  Reject
                </button>
              </div>

              {decision.type === 'reject' && (
                <label className="reason-field">
                  <span>Reason for rejection (optional)</span>
                  <input
                    type="text"
                    value={decision.reason}
                    maxLength={300}
                    placeholder="Rejected by staff"
                    disabled={busy}
                    onChange={(event) => setReason(index, event.target.value)}
                  />
                </label>
              )}
            </div>
          )
        })}
      </div>

      <div className="approval-footer">
        <span className="approval-hint">
          {ready
            ? 'Ready to submit your decision.'
            : 'Choose approve or reject for every refund.'}
        </span>
        <button type="submit" className="btn primary" disabled={!ready || busy}>
          {busy ? 'Submitting…' : 'Submit decision'}
        </button>
      </div>
    </form>
  )
}

export default ApprovalCard
