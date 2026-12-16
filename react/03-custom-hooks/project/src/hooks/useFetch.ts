import { useState, useEffect } from 'react'

export type State<T> =
  | { status: 'loading' }
  | { status: 'success'; data: T }
  | { status: 'error'; error: string }

// TODO: Implement useFetch
// - Accept a URL string (or null to skip fetching)
// - Return State<T>
// - Handle loading, success, error states
// - Cancel in-flight requests on cleanup
// - Support nullable URLs (don't fetch if url is null)

export function useFetch<T>(_url: string | null): State<T> {
  return { status: 'loading' }
}
