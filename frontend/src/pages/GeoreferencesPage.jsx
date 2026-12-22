
import { useCallback, useEffect, useState } from "react";
import {
  Globe2,
  MapPin,
  FileText,
  Hash,
  RefreshCw,
  AlertCircle,
  LoaderCircle,
} from "lucide-react";
import "./GeoreferencesPage.css";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export default function GeoreferencesPage() {
  const [locations, setLocations] = useState([]);
  const [limit, setLimit] = useState(10);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchLocations = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await fetch(
        `${API_URL}/api/analytics/top-georeferences?limit=${limit}`
      );

      if (!response.ok) {
        throw new Error(`Request failed: ${response.status}`);
      }

      const data = await response.json();
      setLocations(data.locations || []);
    } catch (err) {
      setError(err.message || "Failed to load georeferences.");
    } finally {
      setLoading(false);
    }
  }, [limit]);

  useEffect(() => {
    fetchLocations();
  }, [fetchLocations]);

  const totalMentions = locations.reduce(
    (sum, location) => sum + location.mention_count,
    0
  );

  const totalDocuments = locations.reduce(
    (sum, location) => sum + location.document_count,
    0
  );

  return (
    <main className="geo-page">
      <header className="geo-header">
        <div>
          <div className="geo-eyebrow">
            <Globe2 size={16} />
            REUTERS DATA ANALYTICS
          </div>

          <h1>Top Georeferences</h1>

          <p>
            Explore the most frequently mentioned geographical locations
            across Reuters articles.
          </p>
        </div>

        <button
          className="geo-refresh"
          onClick={fetchLocations}
          disabled={loading}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </header>

      <section className="geo-stats">
        <StatCard
          icon={<MapPin />}
          label="Locations"
          value={locations.length}
        />

        <StatCard
          icon={<FileText />}
          label="Article references"
          value={totalDocuments.toLocaleString()}
        />

        <StatCard
          icon={<Hash />}
          label="Total mentions"
          value={totalMentions.toLocaleString()}
        />
      </section>

      <section className="geo-content">
        <div className="geo-section-header">
          <div>
            <h2>Most Mentioned Locations</h2>
            <p>Ranked by total number of mentions.</p>
          </div>

          <select
            value={limit}
            onChange={(event) => setLimit(Number(event.target.value))}
          >
            <option value={5}>Top 5</option>
            <option value={10}>Top 10</option>
            <option value={20}>Top 20</option>
            <option value={50}>Top 50</option>
            <option value={100}>Top 100</option>
          </select>
        </div>

        {loading ? (
          <div className="geo-state">
            <LoaderCircle className="geo-spinner" size={30} />
            <p>Loading geographical data...</p>
          </div>
        ) : error ? (
          <div className="geo-error">
            <AlertCircle size={22} />
            <div>
              <strong>Unable to load data</strong>
              <p>{error}</p>
              <button onClick={fetchLocations}>Try again</button>
            </div>
          </div>
        ) : locations.length === 0 ? (
          <div className="geo-state">
            <Globe2 size={30} />
            <p>No geographical references found.</p>
          </div>
        ) : (
          <div className="geo-table-wrapper">
            <table className="geo-table">
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Location</th>
                  <th>Documents</th>
                  <th>Mentions</th>
                  <th>Coordinates</th>
                </tr>
              </thead>

              <tbody>
                {locations.map((location, index) => (
                  <tr key={`${location.name}-${index}`}>
                    <td>
                      <span className="geo-rank">
                        #{index + 1}
                      </span>
                    </td>

                    <td>
                      <div className="geo-location-name">
                        <span className="geo-location-icon">
                          <MapPin size={17} />
                        </span>
                        <strong>{location.name}</strong>
                      </div>
                    </td>

                    <td>
                      {location.document_count.toLocaleString()}
                    </td>

                    <td>
                      <span className="geo-mentions">
                        {location.mention_count.toLocaleString()}
                      </span>
                    </td>

                    <td className="geo-coordinates">
                      {location.coordinates
                        ? `${location.coordinates.lat.toFixed(4)}, ${location.coordinates.lon.toFixed(4)}`
                        : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <footer className="geo-footer">
        Reuters Geospatial Analytics · Task 5C
      </footer>
    </main>
  );
}

function StatCard({ icon, label, value }) {
  return (
    <article className="geo-stat-card">
      <div className="geo-stat-icon">{icon}</div>
      <div>
        <p>{label}</p>
        <strong>{value.toLocaleString()}</strong>
      </div>
    </article>
  );
}
