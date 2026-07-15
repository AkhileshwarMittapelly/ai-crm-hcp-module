import React, { useEffect, useRef, useState } from "react";
import { searchHCPs } from "../api/interactionApi";

export default function HCPAutocomplete({ value, onSelect }) {
  const [query, setQuery] = useState(value?.full_name ?? "");
  const [results, setResults] = useState([]);
  const [open, setOpen] = useState(false);
  const debounceRef = useRef(null);

  useEffect(() => {
    if (!open) return;
    clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(async () => {
      try {
        const data = await searchHCPs(query);
        setResults(data);
      } catch {
        setResults([]);
      }
    }, 250);
    return () => clearTimeout(debounceRef.current);
  }, [query, open]);

  return (
    <div className="hcp-autocomplete">
      <label className="field-label" htmlFor="hcp-search">Healthcare professional</label>
      <input
        id="hcp-search"
        className="text-input"
        placeholder="Search by name or institution…"
        value={query}
        onChange={(e) => {
          setQuery(e.target.value);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
      />
      {open && results.length > 0 && (
        <ul className="hcp-autocomplete__list">
          {results.map((hcp) => (
            <li
              key={hcp.id}
              className="hcp-autocomplete__item"
              onMouseDown={() => {
                onSelect(hcp);
                setQuery(hcp.full_name);
                setOpen(false);
              }}
            >
              <span className="hcp-autocomplete__name">{hcp.full_name}</span>
              <span className="hcp-autocomplete__meta">
                {hcp.specialty || "—"} · {hcp.institution || "—"}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
