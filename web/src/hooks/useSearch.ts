import { useState, useCallback, useRef } from 'react';
import type { SearchResult } from '../types';
import * as api from '../api/client';

export type SearchMode = 'all' | 'semantic' | 'keyword';

export function useSearch() {
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [query, setQuery] = useState('');
  const [mode, setMode] = useState<SearchMode>('all');
  const timerRef = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const modeRef = useRef(mode);
  modeRef.current = mode;

  const doSearch = useCallback(async (q: string) => {
    if (!q.trim()) { setResults([]); return; }
    setLoading(true);
    try {
      const data = await api.search(q, modeRef.current);
      setResults(data);
    } catch {
      setResults([]);
    } finally {
      setLoading(false);
    }
  }, []);

  const search = useCallback((q: string) => {
    setQuery(q);
    if (timerRef.current) clearTimeout(timerRef.current);
    timerRef.current = setTimeout(() => doSearch(q), 300);
  }, [doSearch]);

  const changeMode = useCallback((m: string) => {
    setMode(m as SearchMode);
  }, []);

  return { results, loading, query, mode, setMode: changeMode, search };
}
