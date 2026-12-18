function formatArgs(args) {
  return JSON.stringify(args ?? {})
}

function Message({ message }) {
  const isUser = message.role === 'user'
  const tools = message.tools || []

  return (
    <div className={`message-row ${isUser ? 'user' : 'assistant'}`}>
      {!isUser && (
        <span className="avatar" aria-hidden="true">
          QB
        </span>
      )}
      <div className="message-stack">
        {tools.length > 0 && (
          <ul className="tool-list" aria-label="Tools used">
            {tools.map((tool, index) => (
              <li className="tool-chip" key={`${tool.name}-${index}`}>
                <span className="tool-name">{tool.name}</span>
                <span className="tool-args">{formatArgs(tool.args)}</span>
              </li>
            ))}
          </ul>
        )}
        <div className="bubble">{message.content}</div>
      </div>
    </div>
  )
}

export default Message
