
import { useState } from 'react'
import { searchQuery } from '../api/queryApi.js'
import ResultsList from '../component/ResultsList.jsx'
import SearchBar from '../component/SearchBar.jsx'
import '../App.css'

function SearchPage() {
  const [query, setQuery] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleSearch(event) {
    event.preventDefault()
    const value = query.trim()

    if (!value) {
      setError('Enter a query to search.')
      return
    }

    setLoading(true)
    setError('')

    try {
      setResult(await searchQuery(value))
    } catch (requestError) {
      setError(requestError.message || 'Search failed. Please try again.')
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className={`app${result ? ' app--results' : ''}`}>
      <section className="search-panel">
        <p className="eyebrow">REUTERS ARTICLE SEARCH</p>
        <h1>Find the story</h1>
        <p className="intro">Search by topic, place, or date.</p>

        <SearchBar
          query={query}
          onQueryChange={setQuery}
          onSubmit={handleSearch}
          loading={loading}
        />

        {error && (
          <p className="error-message" role="alert">
            {error}
          </p>
        )}
      </section>

      {result && <ResultsList data={result} />}
    </main>
  )
}

export default SearchPage
