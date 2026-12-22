
import { useEffect, useState } from 'react'
import { Search, RefreshCw, TrendingUp, FileText } from 'lucide-react'
import './TimelinePage.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

function TimelinePage() {
  const [query, setQuery] = useState('')
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function fetchTimeline(searchQuery = '') {
    setLoading(true)
    setError('')

    try {
      const params = new URLSearchParams()

      if (searchQuery.trim()) {
        params.set('q', searchQuery.trim())
      }

      const url = `${API_URL}/api/analytics/timeline?${params.toString()}`
      const response = await fetch(url)

      if (!response.ok) {
        const body = await response.json()
        throw new Error(body.detail || 'Failed to load timeline')
      }

      const result = await response.json()
      setData(result)
    } catch (err) {
      setError(err.message || 'Something went wrong')
      setData(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchTimeline()
  }, [])

  function handleSearch(event) {
    event.preventDefault()
    fetchTimeline(query)
  }

  function handleReset() {
    setQuery('')
    fetchTimeline()
  }

  const timeline = data?.timeline || []
  const maxCount = Math.max(
    ...timeline.map(item => item.document_count),
    1
  )

  const width = 1000
  const height = 320
  const padding = { top: 25, right: 25, bottom: 45, left: 55 }

  const chartWidth = width - padding.left - padding.right
  const chartHeight = height - padding.top - padding.bottom

  const points = timeline.map((item, index) => ({
    x: padding.left + (index / Math.max(timeline.length - 1, 1)) * chartWidth,
    y: padding.top + chartHeight -
      (item.document_count / maxCount) * chartHeight,
    ...item
  }))

  const linePath = points
    .map((point, index) =>
      `${index === 0 ? 'M' : 'L'} ${point.x} ${point.y}`
    )
    .join(' ')

  const areaPath = points.length
    ? `${linePath} L ${points[points.length - 1].x} ${padding.top + chartHeight} L ${points[0].x} ${padding.top + chartHeight} Z`
    : ''

  const tickIndexes = [0, 1, 2, 3, 4].map(
    value => Math.round(value * (timeline.length - 1) / 4)
  )

  return (
    <main className="timeline-page">
      <section className="timeline-header">
        <div>
          <p className="timeline-eyebrow">REUTERS ANALYTICS</p>
          <h1>Documents over Time</h1>
          <p className="timeline-description">
            Explore how article coverage changes over time.
          </p>
        </div>
      </section>

      <form className="timeline-search" onSubmit={handleSearch}>
        <Search size={19} />

        <input
          value={query}
          onChange={event => setQuery(event.target.value)}
          placeholder="Search topic or place (e.g. crude oil in the Persian Gulf)"
        />

        <button type="submit" disabled={loading}>
          Search
        </button>

        <button
          type="button"
          className="timeline-reset"
          onClick={handleReset}
          disabled={loading}
          title="Reset search"
        >
          <RefreshCw size={17} />
        </button>
      </form>

      {error && (
        <div className="timeline-error">
          {error}
        </div>
      )}

      {loading ? (
        <div className="timeline-loading">
          Loading timeline...
        </div>
      ) : data && (
        <>
          <section className="timeline-stats">
            <div className="timeline-stat-card">
              <div className="stat-icon">
                <FileText size={21} />
              </div>
              <div>
                <p>Total Documents</p>
                <h2>{data.total_documents.toLocaleString()}</h2>
              </div>
            </div>

            <div className="timeline-stat-card">
              <div className="stat-icon">
                <TrendingUp size={21} />
              </div>
              <div>
                <p>Days Covered</p>
                <h2>{timeline.length}</h2>
              </div>
            </div>
          </section>

          <section className="timeline-chart-card">
            <div className="chart-heading">
              <div>
                <h2>Daily Article Volume</h2>
                <p>
                  {data.start_date} — {data.end_date}
                </p>
              </div>

              <span className="chart-unit">Articles / day</span>
            </div>

            {timeline.length > 0 ? (
              <div className="chart-container">
                <svg
                  viewBox={`0 0 ${width} ${height}`}
                  className="timeline-svg"
                  role="img"
                  aria-label="Daily number of articles over time"
                >
                  {[0, 1, 2, 3, 4].map(index => {
                    const y = padding.top + (chartHeight * index / 4)
                    const value = Math.round(maxCount * (4 - index) / 4)

                    return (
                      <g key={index}>
                        <line
                          x1={padding.left}
                          y1={y}
                          x2={width - padding.right}
                          y2={y}
                          stroke="#e8edf3"
                          strokeDasharray="4 5"
                        />
                        <text
                          x={padding.left - 12}
                          y={y + 4}
                          textAnchor="end"
                          fill="#8491a5"
                          fontSize="12"
                        >
                          {value}
                        </text>
                      </g>
                    )
                  })}

                  <path
                    d={areaPath}
                    fill="#4778d5"
                    fillOpacity="0.10"
                  />

                  <path
                    d={linePath}
                    fill="none"
                    stroke="#4778d5"
                    strokeWidth="2.5"
                    strokeLinejoin="round"
                    strokeLinecap="round"
                  />

                  {tickIndexes.map(index => {
                    const point = points[index]
                    if (!point) return null

                    return (
                      <text
                        key={index}
                        x={point.x}
                        y={height - 12}
                        textAnchor="middle"
                        fill="#8491a5"
                        fontSize="12"
                      >
                        {point.date}
                      </text>
                    )
                  })}
                </svg>
              </div>
            ) : (
              <p className="timeline-empty">No data available.</p>
            )}

            <div className="chart-footer">
              <span>
                <span className="chart-legend-dot" />
                Daily documents
              </span>
              <span>Maximum: {maxCount.toLocaleString()}</span>
            </div>
          </section>
        </>
      )}
    </main>
  )
}

export default TimelinePage
