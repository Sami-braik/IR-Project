import { useEffect, useRef, useState } from 'react'
import { getAutocomplete } from '../api/queryApi.js'


const MIN_QUERY_LENGTH = 3
const DEBOUNCE_DELAY = 300


function SearchBar({
  query,
  onQueryChange,
  onSubmit,
  loading,
}) {
  const [suggestions, setSuggestions] = useState([])
  const [activeIndex, setActiveIndex] = useState(-1)
  const [isOpen, setIsOpen] = useState(false)

  const listRef = useRef(null)

  const showSuggestions =
    isOpen && suggestions.length > 0 && !loading


  useEffect(() => {
    const text = query.trim()

    if (
      text.length < MIN_QUERY_LENGTH ||
      !isOpen ||
      loading
    ) {
      return
    }

    const controller = new AbortController()

    const timer = setTimeout(async () => {
      try {
        const titles = await getAutocomplete(
          text,
          controller.signal
        )

        if (!controller.signal.aborted) {
          setSuggestions(titles)
          setActiveIndex(-1)
        }
      } catch (error) {
        if (error.name !== 'AbortError') {
          console.error('Autocomplete failed:', error)
          setSuggestions([])
        }
      }
    }, DEBOUNCE_DELAY)

    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [query, isOpen, loading])


  useEffect(() => {
    if (activeIndex >= 0) {
      listRef.current?.children[activeIndex]?.scrollIntoView({
        block: 'nearest',
      })
    }
  }, [activeIndex])


  function closeSuggestions() {
    setIsOpen(false)
    setSuggestions([])
    setActiveIndex(-1)
  }


  function handleChange(event) {
    const value = event.target.value

    onQueryChange(value)
    setSuggestions([])
    setActiveIndex(-1)
    setIsOpen(value.trim().length >= MIN_QUERY_LENGTH)
  }


  function selectSuggestion(title) {
    onQueryChange(title)
    closeSuggestions()
  }


  function handleKeyDown(event) {
    if (event.nativeEvent.isComposing) {
      return
    }

    if (event.key === 'Escape') {
      event.preventDefault()
      closeSuggestions()
      return
    }

    if (!showSuggestions) {
      return
    }

    switch (event.key) {
      case 'ArrowDown':
        event.preventDefault()

        setActiveIndex((current) =>
          (current + 1) % suggestions.length
        )
        break

      case 'ArrowUp':
        event.preventDefault()

        setActiveIndex((current) =>
          current <= 0
            ? suggestions.length - 1
            : current - 1
        )
        break

      case 'Enter':
        if (activeIndex >= 0) {
          event.preventDefault()
          selectSuggestion(suggestions[activeIndex])
        }
        break

      default:
        break
    }
  }


  function handleSubmit(event) {
    closeSuggestions()
    onSubmit(event)
  }


  return (
    <div className="autocomplete-container">
      <form
        className="search-bar"
        onSubmit={handleSubmit}
      >
        <input
          type="search"
          role="combobox"
          aria-label="Search query"
          aria-autocomplete="list"
          aria-expanded={showSuggestions}
          aria-controls={
            showSuggestions ? 'title-suggestions' : undefined
          }
          aria-activedescendant={
            activeIndex >= 0
              ? `suggestion-${activeIndex}`
              : undefined
          }
          placeholder="Try: cocoa harvest in Brazil, February 1987"
          value={query}
          onChange={handleChange}
          onKeyDown={handleKeyDown}
          onBlur={closeSuggestions}
          onFocus={() => {
            if (query.trim().length >= MIN_QUERY_LENGTH) {
              setIsOpen(true)
            }
          }}
          autoComplete="off"
          disabled={loading}
        />

        <button type="submit" disabled={loading}>
          {loading ? 'Searching…' : 'Search'}
        </button>
      </form>

      {showSuggestions && (
        <ul
          ref={listRef}
          id="title-suggestions"
          className="autocomplete-dropdown"
          role="listbox"
          aria-label="Article title suggestions"
        >
          {suggestions.map((title, index) => (
            <li
              key={title}
              id={`suggestion-${index}`}
              role="option"
              aria-selected={activeIndex === index}
              className={`autocomplete-item ${
                activeIndex === index
                  ? 'autocomplete-item--active'
                  : ''
              }`}
              onMouseDown={(event) => {
                event.preventDefault()
              }}
              onMouseEnter={() => setActiveIndex(index)}
              onClick={() => selectSuggestion(title)}
            >
              <svg
                className="autocomplete-icon"
                width="17"
                height="17"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                aria-hidden="true"
              >
                <circle cx="11" cy="11" r="7" />
                <path d="M16 16l5 5" />
              </svg>

              <span>{title}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}


export default SearchBar