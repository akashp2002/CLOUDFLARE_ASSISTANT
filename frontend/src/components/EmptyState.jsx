import Composer from './Composer'
import { LayersIcon, QuoteIcon, SortIcon } from './icons'

// Corpus facts shown on the landing page. Update if the dataset changes
// (backend/data/raw/manifest.json, backend/data/embeddings/).
const CORPUS = { documents: 99, passages: 1204, years: '2012–2026' }

const EXAMPLES = [
  { tag: 'Timeline', question: 'How long did the January 22, 2026 route leak last?' },
  { tag: 'Root cause', question: 'What caused the Cloudflare outage on February 20, 2026?' },
  { tag: 'Response', question: 'How did Cloudflare respond to the .de TLD DNSSEC outage?' },
  { tag: 'Architecture', question: 'Why was Workers KV redesigned, and what changed?' },
]

const PIPELINE = [
  {
    icon: LayersIcon,
    title: 'Hybrid search',
    text: 'BM25 keyword and dense vector search, fused with Reciprocal Rank Fusion.',
  },
  {
    icon: SortIcon,
    title: 'Reranking',
    text: 'A cross-encoder re-scores the top 8 passages against your question.',
  },
  {
    icon: QuoteIcon,
    title: 'Grounded answer',
    text: 'The LLM answers only from the best passages, cites each claim, and says so when the reports don’t cover it.',
  },
]

export default function EmptyState({ draft, onDraftChange, onAsk, warming }) {
  return (
    <div className="empty-state">
      <section className="hero">
        <p className="eyebrow">
          {CORPUS.documents} public postmortems · {CORPUS.passages} passages · {CORPUS.years}
        </p>
        <h1>Ask anything about Cloudflare incidents</h1>
        <p className="hero-lede">
          Answers come straight from Cloudflare’s own postmortems, with a source for
          every claim.
        </p>
      </section>

      <Composer
        value={draft}
        onChange={onDraftChange}
        onSubmit={() => onAsk(draft)}
        onStop={() => {}}
        loading={false}
        placeholder="e.g. What caused the February 2026 outage?"
        autoFocus
      />

      {warming && (
        <p className="warm-note" role="status">
          <span className="badge-pulse" aria-hidden="true" />
          Waking up the search engine. Your first answer may take a little longer.
        </p>
      )}

      <section className="examples" aria-label="Example questions">
        {EXAMPLES.map(({ tag, question }) => (
          <button
            key={question}
            type="button"
            className="example"
            onClick={() => onAsk(question)}
          >
            <span className="example-tag">{tag}</span>
            <span className="example-question">{question}</span>
          </button>
        ))}
      </section>

      <section className="pipeline" aria-labelledby="pipeline-heading">
        <h2 id="pipeline-heading" className="section-label">
          How it works
        </h2>
        <ol className="pipeline-steps">
          {PIPELINE.map(({ icon: StepIcon, title, text }, index) => (
            <li key={title} className="pipeline-step">
              <span className="pipeline-icon">
                <StepIcon />
              </span>
              <div>
                <h3>
                  <span className="pipeline-index">{index + 1}</span>
                  {title}
                </h3>
                <p>{text}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>
    </div>
  )
}
