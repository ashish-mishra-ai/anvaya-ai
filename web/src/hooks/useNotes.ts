import { useState, useEffect, useCallback } from 'react';
import type { Note } from '../types';
import * as api from '../api/client';

export function useNotes(params?: {
  type?: string;
  favorite?: boolean;
  sort?: string;
}) {
  const [notes, setNotes] = useState<Note[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getNotes(params);
      setNotes(data);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load notes');
    } finally {
      setLoading(false);
    }
  }, [params?.type, params?.favorite, params?.sort]);

  useEffect(() => { load(); }, [load]);

  return { notes, loading, error, reload: load };
}

export function useNote(id: string | undefined) {
  const [note, setNote] = useState<Note | null>(null);
  const [loading, setLoading] = useState(!!id);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) { setNote(null); setLoading(false); return; }
    setLoading(true);
    api.getNote(id)
      .then(setNote)
      .catch((e: unknown) => setError(e instanceof Error ? e.message : 'Failed to load note'))
      .finally(() => setLoading(false));
  }, [id]);

  return { note, loading, error, setNote };
}
