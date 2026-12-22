function SearchBar({ query, onQueryChange, onSubmit, loading }) {
  return (
    <form className="search-bar" onSubmit={onSubmit}>
      <input
        aria-label="Search query"
        type="search"
        placeholder="Try: cocoa harvest in Brazil, February 1987"
        value={query}
        onChange={(event) => onQueryChange(event.target.value)}
        disabled={loading}
      />
      <button type="submit" disabled={loading}>
        {loading ? 'Searching…' : 'Search'}
      </button>
    </form>
  )
}

export default SearchBar
