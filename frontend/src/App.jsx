
import { Routes, Route } from 'react-router-dom'

import Navbar from './component/Navbar'
import SearchPage from './pages/SearchPage'
import GeoreferencesPage from './pages/GeoreferencesPage'

function App() {
  return (
    <>
      <Navbar />

      <Routes>
        <Route path="/" element={<SearchPage />} />
        <Route
          path="/georeferences"
          element={<GeoreferencesPage />}
        />
      </Routes>
    </>
  )
}

export default App
