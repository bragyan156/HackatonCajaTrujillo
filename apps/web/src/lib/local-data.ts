/** Prefix of every browser-stored key the CAUCE modules own (cases, scenario, ...). */
export const LOCAL_DATA_PREFIX = 'cauce.'

/** Removes CAUCE data kept in localStorage, so the next user does not inherit it. */
export function clearLocalData(storage: Storage = localStorage): void {
  try {
    Object.keys(storage)
      .filter((key) => key.startsWith(LOCAL_DATA_PREFIX))
      .forEach((key) => storage.removeItem(key))
  } catch {
    // Storage unavailable (private mode): nothing was persisted.
  }
}
