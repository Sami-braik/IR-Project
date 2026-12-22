async function request(path, options) {
  const response = await fetch(path, options)

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))

    throw new Error(
      error.detail || `Request failed (${response.status})`
    )
  }

  return response.json()
}


export async function searchQuery(query) {
  await request('/query', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ query }),
  })

  return request('/query')
}


export async function getAutocomplete(query, signal) {
  const params = new URLSearchParams({
    q: query.trim(),
  })

  const data = await request(
    `/api/autocomplete?${params}`,
    { signal }
  )

  return data.suggestions
}