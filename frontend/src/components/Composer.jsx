import { useLayoutEffect, useRef } from 'react'
import { ArrowUpIcon, StopIcon } from './icons'

const MAX_HEIGHT = 168
const MAX_QUESTION_CHARS = 500 // the server rejects longer questions
const SHOW_COUNT_FROM = 400

/**
 * Question input. Enter sends, Shift+Enter adds a line. While an answer is
 * streaming the send button becomes a stop button.
 */
export default function Composer({
  value,
  onChange,
  onSubmit,
  onStop,
  loading,
  placeholder,
  autoFocus = false,
}) {
  const textareaRef = useRef(null)

  // Grow with the text up to MAX_HEIGHT, then scroll.
  useLayoutEffect(() => {
    const textarea = textareaRef.current
    if (!textarea) return
    textarea.style.height = 'auto'
    textarea.style.height = `${Math.min(textarea.scrollHeight, MAX_HEIGHT)}px`
  }, [value])

  function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      if (!loading) onSubmit()
    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    if (loading) onStop()
    else onSubmit()
  }

  const canSend = value.trim().length > 0

  return (
    <form className="composer" onSubmit={handleSubmit}>
      <label htmlFor="question-input" className="visually-hidden">
        Your question
      </label>
      <textarea
        id="question-input"
        ref={textareaRef}
        rows={1}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={handleKeyDown}
        placeholder={placeholder}
        maxLength={MAX_QUESTION_CHARS}
        autoFocus={autoFocus}
      />
      {value.length >= SHOW_COUNT_FROM && (
        <span className="composer-count" aria-live="polite">
          {value.length}/{MAX_QUESTION_CHARS}
        </span>
      )}
      <button
        type="submit"
        className={`composer-button ${loading ? 'is-stop' : ''}`}
        disabled={!loading && !canSend}
        aria-label={loading ? 'Stop generating' : 'Ask'}
        title={loading ? 'Stop generating' : 'Ask (Enter)'}
      >
        {loading ? <StopIcon /> : <ArrowUpIcon />}
      </button>
    </form>
  )
}
