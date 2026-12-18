const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

async function request(path, options = {}) {
  let response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
    })
  } catch {
    throw new Error(
      'Could not reach the copilot server. Make sure the backend is running on port 8000.',
    )
  }

  let data = null
  try {
    data = await response.json()
  } catch {
    data = null
  }

  if (!response.ok) {
    const detail = data?.detail
    let message = 'Something went wrong. Please try again.'
    if (typeof detail === 'string') {
      message = detail
    } else if (Array.isArray(detail)) {
      message = detail.map((item) => item.msg).filter(Boolean).join(' ') || message
    }
    throw new Error(message)
  }
  return data
}

export function sendMessage(threadId, message) {
  return request('/api/chat', {
    method: 'POST',
    body: JSON.stringify({ message, thread_id: threadId || null }),
  })
}

export function sendDecisions(threadId, decisions) {
  return request(`/api/chat/${encodeURIComponent(threadId)}/approval`, {
    method: 'POST',
    body: JSON.stringify({ decisions }),
  })
}

export function fetchLogSummary() {
  return request('/api/logs/summary')
}

export function fetchRecentLogs(last = 20) {
  return request(`/api/logs/recent?last=${last}`)
}

export function fetchStaffOverview() {
  return request('/api/staff/overview')
}
