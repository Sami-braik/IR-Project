import { Routes, Route } from "react-router-dom";

import Navbar from "./component/Navbar";
import SearchPage from "./pages/SearchPage";
import GeoreferencesPage from "./pages/GeoreferencesPage";
import TimelinePage from "./pages/TimelinePage";

function App() {
  return (
    <>
      <Navbar />

      <Routes>
        <Route path="/" element={<SearchPage />} />
        <Route path="/georeferences" element={<GeoreferencesPage />} />
        <Route path="/timeline" element={<TimelinePage />} />
      </Routes>
    </>
  );
}

export default App;
