// TODO: Implement useLocalStorage<T>(key: string, initial: T): [T, (value: T) => void]
// - Read initial value from localStorage (handle JSON parse errors)
// - Update localStorage whenever value changes
// - Return [storedValue, setValue] tuple (like useState)

export function useLocalStorage<T>(_key: string, initial: T): [T, (value: T) => void] {
  return [initial, () => {}]
}
