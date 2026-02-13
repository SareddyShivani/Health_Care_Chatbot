import { useState, useRef, useEffect } from 'react'
import './App.css'

const API_URL = import.meta.env.DEV ? '/api' : 'http://localhost:8000'

function App() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [sessionId, setSessionId] = useState(null)
  const [error, setError] = useState(null)
  const messagesEndRef = useRef(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const sendMessage = async () => {
    const trimmed = input.trim()
    if (!trimmed || loading) return

    const userMessage = { role: 'user', content: trimmed }
    setMessages((prev) => [...prev, userMessage])
    setInput('')
    setLoading(true)
    setError(null)

    try {
      const res = await fetch(`${API_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: trimmed,
          session_id: sessionId,
        }),
      })

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}))
        const msg = errData.detail || `Error: ${res.status}`
        throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg))
      }

      const data = await res.json()
      setSessionId(data.session_id)

      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: data.response },
      ])
    } catch (err) {
      const isConnectionError = err.message?.includes('Failed to fetch') || 
        err.message?.includes('Connection refused') || 
        err.message?.includes('NetworkError')
      const friendlyMsg = isConnectionError
        ? 'Cannot connect to the backend. Make sure the Python server is running (uvicorn main:app --port 8000 in the backend folder).'
        : err.message
      setError(friendlyMsg)
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `Sorry, I couldn't process that. ${friendlyMsg}`,
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  const clearChat = async () => {
    if (sessionId) {
      try {
        await fetch(`${API_URL}/sessions/${sessionId}/clear`, {
          method: 'POST',
        })
      } catch (_) {}
    }
    setMessages([])
    setSessionId(null)
    setError(null)
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  return (
    <div className="app">
      <header className="header">
        <div className="header-content">
          <div className="logo">
            <span className="logo-icon">🩺</span>
            <h1>HealthAssist</h1>
          </div>
          <p className="tagline">Your AI-powered healthcare companion</p>
          {sessionId && (
            <button className="clear-btn" onClick={clearChat}>
              Start New Conversation
            </button>
          )}
        </div>
      </header>

      <main className="chat-container">
        <div className="messages">
          {messages.length === 0 && (
            <div className="welcome">
              <div className="welcome-card">
                <h2>Hello! How can I help you today?</h2>
                <p>
                  I'm your healthcare assistant. I can provide general health
                  information based on trusted sources. Ask me about:
                </p>
                <ul>
                  <li>Common cold and flu symptoms</li>
                  <li>Blood pressure management</li>
                  <li>Diabetes care tips</li>
                  <li>First aid for minor injuries</li>
                  <li>Sleep and wellness</li>
                  <li>Heart health</li>
                  <li>Mental health resources</li>
                </ul>
                <p className="disclaimer">
                  ⚠️ This is not a substitute for professional medical advice.
                  Always consult a healthcare provider for medical concerns.
                </p>
              </div>
            </div>
          )}

          {messages.map((msg, i) => (
            <div
              key={i}
              className={`message ${msg.role === 'user' ? 'user' : 'assistant'}`}
            >
              <div className="message-avatar">
                {msg.role === 'user' ? '👤' : '🩺'}
              </div>
              <div className="message-content">
                <div className="message-text">{msg.content}</div>
              </div>
            </div>
          ))}

          {loading && (
            <div className="message assistant">
              <div className="message-avatar">🩺</div>
              <div className="message-content">
                <div className="typing-indicator">
                  <span></span><span></span><span></span>
                </div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {error && (
          <div className="error-banner">
            {error}
          </div>
        )}

        <div className="input-area">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about general health topics..."
            rows={1}
            disabled={loading}
          />
          <button
            className="send-btn"
            onClick={sendMessage}
            disabled={loading || !input.trim()}
          >
            Send
          </button>
        </div>
      </main>
    </div>
  )
}

export default App
