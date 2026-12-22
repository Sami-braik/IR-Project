function formatLocation(geopoint) {
  if (!geopoint || typeof geopoint !== 'object') return null

  const { lat, lon } = geopoint
  if (lat === undefined || lon === undefined) return null
  return `${lat}, ${lon}`
}

function ResultsList({ data }) {
  const query = data.query ?? {}
  const results = data.results ?? []
  const parsedDetails = [
    query.topic && `Topic: ${query.topic}`,
    query.dates?.length && `Dates: ${JSON.stringify(query.dates)}`,
    formatLocation(query.geopoint) && `Location: ${formatLocation(query.geopoint)}`,
  ].filter(Boolean)

  return (
    <section className="results" aria-live="polite">
      <header className="results-heading">
        <h2>{results.length} ranked {results.length === 1 ? 'result' : 'results'}</h2>
        <p>Query: {query.original}</p>
        {parsedDetails.length > 0 && <p>{parsedDetails.join(' · ')}</p>}
      </header>

      {results.length > 0 ? (
        <ol className="result-list">
          {results.map((result) => (
            <li className="result-card" key={result.article_id}>
              <span className="result-rank">{result.rank}</span>
              <div className="result-content">
                <h3>{result.title || `Article ${result.article_id}`}</h3>
                <div className="result-meta">
                  <span>ID: {result.article_id}</span>
                  {result.date && <span>{String(result.date).slice(0, 10)}</span>}
                  {formatLocation(result.geopoint) && (
                    <span>Location: {formatLocation(result.geopoint)}</span>
                  )}
                </div>
                {result.signals && (
                  <div className="signal-list" aria-label="Score breakdown">
                    {Object.entries(result.signals).map(([name, score]) => (
                      <span className="signal" key={name}>
                        {name}: {Number(score).toFixed(2)}
                      </span>
                    ))}
                  </div>
                )}
              </div>
              <span className="result-score">
                Score {Number(result.score).toFixed(3)}
              </span>
            </li>
          ))}
        </ol>
      ) : (
        <p className="empty-results">No matching articles were found.</p>
      )}
    </section>
  )
}

export default ResultsList
