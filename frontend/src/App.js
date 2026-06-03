import React, { useState } from "react";
import SearchPage from "./pages/SearchPage";
import ResultsPage from "./pages/ResultsPage";

export default function App() {
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSearch = async (query, advancedOpts = {}) => {
    setLoading(true);
    setError(null);
    try {
      const body = { query };
      // Merge advanced options if provided
      if (advancedOpts.age) body.age = advancedOpts.age;
      if (advancedOpts.gender) body.gender = advancedOpts.gender;
      if (advancedOpts.comorbidities?.length) body.comorbidities = advancedOpts.comorbidities;
      if (advancedOpts.budget_lakhs) body.budget_lakhs = advancedOpts.budget_lakhs;

      const res = await fetch("/api/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Something went wrong");
      }
      const data = await res.json();
      setResults(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setResults(null);
    setError(null);
  };

  return (
    <div className="min-h-screen">
      {!results ? (
        <SearchPage onSearch={handleSearch} loading={loading} error={error} />
      ) : (
        <ResultsPage results={results} onReset={handleReset} onSearch={handleSearch} loading={loading} />
      )}
    </div>
  );
}
