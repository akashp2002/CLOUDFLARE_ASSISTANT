import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { CITATION, CITATION_HREF_PREFIX, normalizeCitations } from './citations'

/**
 * Renders an answer as Markdown, turning [n] citation markers into small
 * pills that scroll to the matching source card.
 *
 * - While streaming (`citations` is null) markers show as plain pills.
 * - Once the sources are known, markers that don't match one are dropped,
 *   so a refusal (no sources) shows no citation markers at all.
 * - With `interactive` off (earlier turns), pills are not clickable.
 */
export default function AnswerMarkdown({
  text,
  citations,
  onCitationClick,
  interactive = true,
}) {
  const known = citations ? new Set(citations.map((c) => c.number)) : null

  const markdown = normalizeCitations(text).replace(CITATION, (marker, n) => {
    if (known && !known.has(Number(n))) return ''
    return `[${n}](${CITATION_HREF_PREFIX}${n})`
  })

  return (
    <div className="markdown">
      <Markdown
        remarkPlugins={[remarkGfm]}
        components={{
          a({ href = '', children }) {
            if (href.startsWith(CITATION_HREF_PREFIX)) {
              const number = Number(href.slice(CITATION_HREF_PREFIX.length))
              if (!interactive || !known) {
                return <span className="citation-ref is-static">{number}</span>
              }
              return (
                <button
                  type="button"
                  className="citation-ref"
                  aria-label={`Go to source ${number}`}
                  onClick={() => onCitationClick?.(number)}
                >
                  {number}
                </button>
              )
            }
            return (
              <a href={href} target="_blank" rel="noopener noreferrer">
                {children}
              </a>
            )
          },
        }}
      >
        {markdown}
      </Markdown>
    </div>
  )
}
