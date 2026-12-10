/**
 * "How this answer was found": the retrieval trace the API sends before the
 * answer (event type "trace"). Shows the search query, the top keyword (BM25)
 * and vector hits, and how the cross-encoder reranked the fused candidates,
 * marking the passages that were given to the model.
 */

function formatMs(ms) {
  if (ms == null) return ''
  return ms >= 1000 ? `${(ms / 1000).toFixed(1)} s` : `${ms} ms`
}

function shortDate(iso) {
  const date = new Date(`${iso}T00:00:00Z`)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', timeZone: 'UTC' })
}

function HitList({ title, caption, hits, selectedIds, scoreDigits }) {
  return (
    <div className="trace-column">
      <h4 className="trace-column-title">
        {title}
        <span>{caption}</span>
      </h4>
      <ol className="trace-hits">
        {hits.map((hit) => (
          <li
            key={hit.chunk_id}
            className={`trace-hit ${selectedIds.has(hit.chunk_id) ? 'is-selected' : ''}`}
          >
            <span className="trace-hit-text">
              <span className="trace-hit-title">{hit.title}</span>
              <span className="trace-hit-section">
                {[shortDate(hit.date), hit.section].filter(Boolean).join(' · ')}
              </span>
            </span>
            <span className="trace-score">{hit.score?.toFixed(scoreDigits)}</span>
          </li>
        ))}
      </ol>
    </div>
  )
}

function Movement({ from, to }) {
  const change = from - to
  if (change > 0) return <span className="trace-move is-up" title={`Was #${from} before reranking`}>▲{change}</span>
  if (change < 0) return <span className="trace-move is-down" title={`Was #${from} before reranking`}>▼{-change}</span>
  return <span className="trace-move" title="Same position as before reranking">–</span>
}

export default function RetrievalTrace({ trace, question, citedNumbers, onSourceClick }) {
  const reranked = trace.reranked || []
  const selectedIds = new Set(reranked.filter((hit) => hit.selected).map((hit) => hit.chunk_id))
  const timings = trace.timings_ms || {}
  const total = Object.values(timings).reduce((sum, ms) => sum + ms, 0)
  const reranker = trace.reranker
  const weights = trace.fusion?.weights
  const missingYears = trace.date_check?.years || []
  const yearList = missingYears.join(' or ')

  return (
    <details className="trace">
      <summary className="trace-summary">
        <span className="trace-chevron" aria-hidden="true" />
        <span className="trace-summary-title">How this answer was found</span>
        <span className="trace-summary-meta">
          Keyword + vector search
          {reranker && ` · reranked ${reranker.candidates}`}
          {reranker && (missingYears.length ? ` · declined: no source covers ${yearList}` : ` · kept ${reranker.kept}`)}
          {total > 0 && ` · ${formatMs(total)}`}
        </span>
      </summary>

      <div className="trace-body">
        <section className="trace-step">
          <h3 className="trace-step-title">
            <span className="trace-step-number">1</span>Search query
          </h3>
          <p className="trace-query">“{trace.search_query}”</p>
          {trace.rewritten ? (
            <p className="trace-note">
              Your follow-up “{question}” was rewritten into a standalone question
              {timings.rewrite != null && ` (${formatMs(timings.rewrite)})`}, so the search
              knows which incident it refers to.
            </p>
          ) : (
            <p className="trace-note">
              Your question, searched as written. Every passage is indexed with its post’s
              title and date, so incident names and dates match.
            </p>
          )}
        </section>

        <section className="trace-step">
          <h3 className="trace-step-title">
            <span className="trace-step-number">2</span>
            {trace.passages
              ? `Two searches over ${trace.passages.toLocaleString('en-US')} passages`
              : 'Two searches'}
          </h3>
          <div className="trace-columns">
            <HitList
              title="Keyword"
              caption={`BM25 score${timings.bm25 != null ? ` · ${formatMs(timings.bm25)}` : ''}`}
              hits={trace.bm25 || []}
              selectedIds={selectedIds}
              scoreDigits={1}
            />
            <HitList
              title="Vector"
              caption={`cosine similarity${timings.vector != null ? ` · ${formatMs(timings.vector)}` : ''}`}
              hits={trace.vector || []}
              selectedIds={selectedIds}
              scoreDigits={3}
            />
          </div>
          <p className="trace-note">
            The two lists are merged with Reciprocal Rank Fusion
            {weights && `, keyword results weighted ${weights.bm25 / weights.vector}×`}.
            <span className="trace-legend">
              <span className="trace-legend-dot" aria-hidden="true" /> given to the model
            </span>
          </p>
        </section>

        {reranked.length > 0 && (
          <section className="trace-step">
            <h3 className="trace-step-title">
              <span className="trace-step-number">3</span>
              {reranker
                ? `Reranked by a cross-encoder${timings.rerank != null ? ` · ${formatMs(timings.rerank)}` : ''}`
                : 'Fused ranking (reranker off)'}
            </h3>
            <ol className="trace-rerank">
              {reranked.map((hit, index) => (
                <li
                  key={hit.chunk_id}
                  className={`trace-rerank-row ${hit.selected ? 'is-selected' : ''}`}
                >
                  <span className="trace-rank">{index + 1}</span>
                  <Movement from={hit.hybrid_rank} to={index + 1} />
                  <span className="trace-hit-text">
                    <span className="trace-hit-title">{hit.title}</span>
                    <span className="trace-hit-section">
                      {[shortDate(hit.date), hit.section].filter(Boolean).join(' · ')}
                    </span>
                  </span>
                  {hit.score != null && (
                    <span className="trace-bar" title={`Relevance ${hit.score.toFixed(3)}`}>
                      <span className="trace-bar-fill" style={{ width: `${Math.max(hit.score * 100, 2)}%` }} />
                      <span className="trace-bar-value">{hit.score.toFixed(2)}</span>
                    </span>
                  )}
                  {hit.selected && hit.source_number && citedNumbers.has(hit.source_number) ? (
                    <button
                      type="button"
                      className="trace-source"
                      onClick={() => onSourceClick(hit.source_number)}
                      title="Given to the model as this source"
                    >
                      [{hit.source_number}]
                    </button>
                  ) : hit.selected && hit.source_number ? (
                    <span className="trace-source is-uncited" title="Given to the model but not cited in the answer">
                      [{hit.source_number}]
                    </span>
                  ) : (
                    <span className="trace-source is-empty" aria-hidden="true" />
                  )}
                </li>
              ))}
            </ol>
            {missingYears.length > 0 ? (
              <p className="trace-decline" role="note">
                Declined before calling the model: the question asks about {yearList}, and none
                of these passages mention it, so an answer would describe a different incident.
              </p>
            ) : reranker && (
              <p className="trace-note">
                {reranker.model} reads the question and each passage together and scores
                relevance from 0 to 1. The top {reranker.kept} become the answer’s numbered sources;
                ▲▼ show the change from the fused ranking.
              </p>
            )}
          </section>
        )}
      </div>
    </details>
  )
}
