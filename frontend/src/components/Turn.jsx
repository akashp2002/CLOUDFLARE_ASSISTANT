import { useState } from 'react'
import AnswerMarkdown from '../AnswerMarkdown'
import RetrievalTrace from './RetrievalTrace'
import {
  AlertIcon,
  CheckIcon,
  CopyIcon,
  ExternalIcon,
  RetryIcon,
  SearchIcon,
} from './icons'

const STEPS = [
  { stage: 'rewrite', label: 'Understanding your follow-up', followUpOnly: true },
  { stage: 'search', label: 'Searching and reranking passages' },
  { stage: 'generate', label: 'Writing a grounded answer' },
]

function hostname(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return ''
  }
}

function PipelineProgress({ stage, isFollowUp, slow }) {
  const steps = STEPS.filter((step) => isFollowUp || !step.followUpOnly)
  const activeIndex = Math.max(
    0,
    steps.findIndex((step) => step.stage === stage)
  )

  return (
    <div className="progress" role="status" aria-live="polite">
      <ol className="progress-steps">
        {steps.map((step, index) => {
          const state =
            index < activeIndex ? 'done' : index === activeIndex ? 'active' : 'pending'
          return (
            <li key={step.stage} className={`progress-step is-${state}`}>
              <span className="progress-dot" aria-hidden="true">
                {state === 'done' && <CheckIcon size={11} strokeWidth="3" />}
              </span>
              {step.label}
              {state === 'active' && <span className="visually-hidden"> (in progress)</span>}
            </li>
          )
        })}
      </ol>
      {slow && (
        <p className="progress-note">
          The server is waking up after being idle. The first answer can take up to a
          minute.
        </p>
      )}
    </div>
  )
}

function StatusBadge({ turn }) {
  if (turn.state === 'streaming') {
    return (
      <span className="badge is-live">
        <span className="badge-pulse" aria-hidden="true" />
        Writing
      </span>
    )
  }
  if (turn.state === 'stopped') {
    return <span className="badge is-muted">Stopped</span>
  }
  if (turn.grounded) {
    const count = turn.citations.length
    return (
      <span className="badge is-grounded">
        <CheckIcon size={12} strokeWidth="3" />
        Grounded in {count} {count === 1 ? 'source' : 'sources'}
      </span>
    )
  }
  return <span className="badge is-muted">Not covered by the reports</span>
}

export default function Turn({ turn, highlightedSource, onCitationClick, onRetry }) {
  const [copied, setCopied] = useState(false)
  const sources = turn.citations || []
  const streaming = turn.state === 'streaming'

  async function copyAnswer() {
    const sourceLines = sources.map((s) => `[${s.number}] ${s.title} — ${s.url}`)
    const text = [turn.answer, sourceLines.length ? `\nSources:\n${sourceLines.join('\n')}` : '']
      .join('\n')
      .trim()
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      setTimeout(() => setCopied(false), 1600)
    } catch {
      // Clipboard access can be refused (e.g. insecure context); nothing to do.
    }
  }

  return (
    <article className="turn" id={`turn-${turn.id}`} aria-busy={streaming}>
      <h2 className="turn-question">{turn.question}</h2>

      {turn.searchQuery && (
        <p className="turn-rewrite">
          <SearchIcon size={13} />
          Searched for “{turn.searchQuery}”
        </p>
      )}

      {streaming && !turn.answer && (
        <PipelineProgress stage={turn.stage} isFollowUp={turn.isFollowUp} slow={turn.slow} />
      )}

      {turn.answer && (
        <section className="answer" aria-label="Answer">
          <div className="answer-meta">
            <span className="section-label">Answer</span>
            <StatusBadge turn={turn} />
          </div>
          <AnswerMarkdown
            text={turn.answer}
            citations={streaming ? null : sources}
            onCitationClick={(number) => onCitationClick(turn.id, number)}
          />
        </section>
      )}

      {turn.state === 'stopped' && !turn.answer && (
        <p className="turn-note">Stopped before an answer was written.</p>
      )}

      {turn.state === 'error' && (
        <div className="turn-error" role="alert">
          <AlertIcon />
          <p>{turn.error}</p>
          <button type="button" className="text-button" onClick={onRetry}>
            <RetryIcon size={14} />
            Try again
          </button>
        </div>
      )}

      {sources.length > 0 && (
        <section className="sources" aria-label="Sources">
          <h3 className="section-label">Sources</h3>
          <ol className="source-grid">
            {sources.map((source) => {
              const isHighlighted =
                highlightedSource?.turnId === turn.id &&
                highlightedSource?.number === source.number
              return (
                <li key={source.number}>
                  <a
                    id={`source-${turn.id}-${source.number}`}
                    className={`source ${isHighlighted ? 'is-highlighted' : ''}`}
                    href={source.url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    <span className="source-top">
                      <span className="source-number">{source.number}</span>
                      <span className="source-host">{hostname(source.url)}</span>
                      <ExternalIcon className="source-external" />
                    </span>
                    <span className="source-title">{source.title}</span>
                    {source.sections?.length > 0 && (
                      <span className="source-sections">{source.sections.join(' · ')}</span>
                    )}
                  </a>
                </li>
              )
            })}
          </ol>
        </section>
      )}

      {turn.trace && turn.answer && (
        <RetrievalTrace
          trace={turn.trace}
          question={turn.question}
          citedNumbers={new Set(sources.map((source) => source.number))}
          onSourceClick={(number) => onCitationClick(turn.id, number)}
        />
      )}

      {(turn.state === 'done' || turn.state === 'stopped') && turn.answer && (
        <div className="turn-actions">
          <button type="button" className="text-button" onClick={copyAnswer}>
            {copied ? <CheckIcon size={14} /> : <CopyIcon size={14} />}
            {copied ? 'Copied' : 'Copy'}
          </button>
        </div>
      )}
    </article>
  )
}
