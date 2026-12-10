import { useEffect, useRef, useState } from 'react'
import './App.css'
import { normalizeCitations } from './citations'
import Composer from './components/Composer'
import EmptyState from './components/EmptyState'
import Turn from './components/Turn'
import { BrandMark, GitHubIcon, PlusIcon } from './components/icons'

const API_BASE = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'
const API_URL = `${API_BASE}/query`
const REPO_URL = 'https://github.com/akashp2002/CLOUDFLARE_ASSISTANT'

const HISTORY_TURNS = 3 // earlier turns sent with a follow-up
const MAX_HISTORY_ANSWER_CHARS = 1500 // the server keeps no more than this of each answer
const SLOW_START_MS = 8000 // after this with no answer yet, explain the cold start
const WARM_POLL_MS = 3000 // while the server loads its models, check again this often
const WARM_POLL_LIMIT = 40 // stop checking after about two minutes

/** Reads the backend's server-sent events and calls onEvent for each one. */
async function readEvents(response, onEvent) {
  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''

  async function processLines(lines) {
    for (const line of lines) {
      if (!line.startsWith('data: ')) continue
      let event
      try {
        event = JSON.parse(line.slice(6))
      } catch (parseError) {
        console.error('Error parsing SSE data', parseError)
        continue
      }
      onEvent(event)
      // Let React paint each token when several arrive in one network read.
      if (event.type === 'content') await new Promise((resolve) => setTimeout(resolve, 0))
    }
  }

  for (;;) {
    const { value, done } = await reader.read()
    if (value) {
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''
      await processLines(lines)
    }
    if (done) break
  }
  if (buffer.trim()) await processLines(buffer.split('\n'))
}

/** An error the server explained (rate limit, blocked input, capacity...). */
class ServiceError extends Error {}

async function requestError(response) {
  try {
    const body = await response.json()
    if (typeof body.detail === 'string') return new ServiceError(body.detail)
  } catch {
    // not JSON: fall through to a generic message
  }
  if (response.status === 429) {
    return new ServiceError('Too many questions in a short time. Please wait a minute and try again.')
  }
  return new Error(`Server responded with status ${response.status}`)
}

/**
 * Calls /health as soon as the page opens. On a host that sleeps when idle,
 * this wakes the server while the visitor is still reading and typing, and
 * the server loads its models before the first question arrives. Returns
 * 'warming' until the server reports its pipeline ready, then 'ready'.
 */
function useServerWarmUp() {
  const [status, setStatus] = useState('checking') // checking | warming | ready | unknown

  useEffect(() => {
    let cancelled = false
    let timer

    async function check(attempt) {
      let pipeline = 'unreachable' // a waking server may refuse or time out at first
      try {
        const response = await fetch(`${API_BASE}/health`, { cache: 'no-store' })
        if (response.ok) pipeline = (await response.json()).pipeline ?? 'ready'
      } catch {
        // keep 'unreachable'
      }
      if (cancelled) return
      if (pipeline === 'ready' || pipeline === 'not_loaded') {
        // not_loaded: warm-up is off or failed; the first question loads it.
        setStatus(pipeline === 'ready' ? 'ready' : 'unknown')
      } else if (attempt < WARM_POLL_LIMIT) {
        setStatus('warming')
        timer = setTimeout(() => check(attempt + 1), WARM_POLL_MS)
      } else {
        setStatus('unknown')
      }
    }

    check(0)
    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [])

  return status
}

function App() {
  const serverStatus = useServerWarmUp()
  const [turns, setTurns] = useState([])
  const [draft, setDraft] = useState('')
  const [highlightedSource, setHighlightedSource] = useState(null)
  const abortRef = useRef(null)
  const nextTurnId = useRef(1)
  const lastTurnId = turns.at(-1)?.id
  const loading = turns.some((turn) => turn.state === 'streaming')

  // Bring each new question to the top of the view.
  useEffect(() => {
    if (lastTurnId == null) return
    document
      .getElementById(`turn-${lastTurnId}`)
      ?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [lastTurnId])

  function updateTurn(id, patch) {
    setTurns((previous) =>
      previous.map((turn) =>
        turn.id === id
          ? { ...turn, ...(typeof patch === 'function' ? patch(turn) : patch) }
          : turn
      )
    )
  }

  async function ask(rawQuestion) {
    const question = rawQuestion.trim()
    if (!question || loading) return

    const history = turns
      .filter((turn) => turn.state === 'done' && turn.answer)
      .slice(-HISTORY_TURNS)
      .flatMap((turn) => [
        { role: 'user', content: turn.question },
        { role: 'assistant', content: turn.answer.slice(0, MAX_HISTORY_ANSWER_CHARS) },
      ])

    const id = nextTurnId.current++
    const isFollowUp = history.length > 0
    setTurns((previous) => [
      ...previous,
      {
        id,
        question,
        isFollowUp,
        state: 'streaming', // streaming | done | stopped | error
        stage: isFollowUp ? 'rewrite' : 'search',
        searchQuery: '',
        answer: '',
        citations: null,
        grounded: null,
        trace: null,
        error: '',
        slow: false,
      },
    ])
    setDraft('')

    const controller = new AbortController()
    abortRef.current = controller
    const slowTimer = setTimeout(
      () => updateTurn(id, (turn) => (turn.answer ? {} : { slow: true })),
      SLOW_START_MS
    )
    let answer = ''
    let streamError = ''

    try {
      const response = await fetch(API_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question, history }),
        signal: controller.signal,
      })
      if (!response.ok) throw await requestError(response)

      await readEvents(response, (event) => {
        if (event.type === 'status') {
          updateTurn(id, { stage: event.stage || 'search' })
        } else if (event.type === 'query') {
          updateTurn(id, { searchQuery: event.text })
        } else if (event.type === 'trace') {
          updateTurn(id, { trace: event })
        } else if (event.type === 'content') {
          answer += event.text
          updateTurn(id, { answer, stage: 'generate', slow: false })
        } else if (event.type === 'replace') {
          // The server withheld what it had streamed (output guardrail).
          answer = event.text
          updateTurn(id, { answer, stage: 'generate', slow: false })
        } else if (event.type === 'error') {
          streamError = event.message
        } else if (event.type === 'citations') {
          updateTurn(id, {
            citations: event.citations || [],
            grounded: Boolean(event.grounded),
          })
        }
      })

      if (streamError) throw new ServiceError(streamError)
      updateTurn(id, (turn) => ({
        state: answer ? 'done' : 'error',
        error: answer ? '' : 'The server returned an empty answer. Please try again.',
        answer: normalizeCitations(answer),
        citations: turn.citations ?? [],
        grounded: turn.grounded ?? false,
      }))
    } catch (error) {
      if (error.name === 'AbortError') {
        updateTurn(id, { state: 'stopped', answer: normalizeCitations(answer), citations: [] })
      } else {
        console.error(error)
        let message = 'Couldn’t reach the answer service. Please try again in a moment.'
        if (error instanceof ServiceError) message = error.message
        else if (answer) message = 'The connection dropped before the answer finished.'
        updateTurn(id, { state: 'error', error: message, answer: normalizeCitations(answer) })
      }
    } finally {
      clearTimeout(slowTimer)
      if (abortRef.current === controller) abortRef.current = null
    }
  }

  function stop() {
    abortRef.current?.abort()
  }

  function retry(turn) {
    setTurns((previous) => previous.filter((t) => t.id !== turn.id))
    ask(turn.question)
  }

  function newConversation() {
    stop()
    setTurns([])
    setDraft('')
    setHighlightedSource(null)
  }

  function scrollToSource(turnId, number) {
    const card = document.getElementById(`source-${turnId}-${number}`)
    if (!card) return
    card.scrollIntoView({ behavior: 'smooth', block: 'center' })
    setHighlightedSource({ turnId, number })
    setTimeout(() => setHighlightedSource(null), 1600)
  }

  const hasThread = turns.length > 0

  return (
    <div className={`app ${hasThread ? 'has-thread' : ''}`}>
      <header className="topbar">
        <div className="topbar-inner">
          <a
            className="brand"
            href="/"
            onClick={(event) => {
              event.preventDefault()
              newConversation()
            }}
          >
            <span className="brand-mark">
              <BrandMark />
            </span>
            <span className="brand-text">
              <span className="brand-name">Incident Intelligence</span>
              <span className="brand-sub">Cloudflare postmortem search</span>
            </span>
          </a>

          <nav className="topbar-actions" aria-label="Main">
            {hasThread && (
              <button
                type="button"
                className="ghost-button"
                onClick={newConversation}
                aria-label="New chat"
              >
                <PlusIcon size={15} />
                <span>New chat</span>
              </button>
            )}
            <a
              className="ghost-button"
              href={REPO_URL}
              aria-label="Source code on GitHub"
              target="_blank"
              rel="noopener noreferrer"
            >
              <GitHubIcon size={15} />
              <span>Source</span>
            </a>
          </nav>
        </div>
      </header>

      <main className="main">
        {hasThread ? (
          <div className="thread">
            {turns.map((turn) => (
              <Turn
                key={turn.id}
                turn={turn}
                highlightedSource={highlightedSource}
                onCitationClick={scrollToSource}
                onRetry={() => retry(turn)}
              />
            ))}
          </div>
        ) : (
          <EmptyState
            draft={draft}
            onDraftChange={setDraft}
            onAsk={ask}
            warming={serverStatus === 'warming'}
          />
        )}
      </main>

      {hasThread ? (
        <div className="dock">
          <div className="dock-inner">
            <Composer
              value={draft}
              onChange={setDraft}
              onSubmit={() => ask(draft)}
              onStop={stop}
              loading={loading}
              placeholder="Ask a follow-up…"
              autoFocus
            />
            <p className="disclaimer">
              Unofficial project, not affiliated with Cloudflare. Answers can be wrong;
              check the linked sources.
            </p>
          </div>
        </div>
      ) : (
        <footer className="footer">
          Unofficial project, not affiliated with Cloudflare. Built on public postmortems
          from the Cloudflare blog.
        </footer>
      )}
    </div>
  )
}

export default App
