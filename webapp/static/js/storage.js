const memoryLocalStorage = new Map();
const memorySessionStorage = new Map();
const warnedStorageKinds = new Set();

function warnStorageOnce(kind, error) {
  if (warnedStorageKinds.has(kind)) return;
  warnedStorageKinds.add(kind);
  const reason = error?.message ? `: ${error.message}` : "";
  console.warn(`[storage] ${kind} khong kha dung, dung memory fallback${reason}`);
}

function createMemoryStorage(map) {
  return {
    getItem(key) {
      return map.has(key) ? map.get(key) : null;
    },
    setItem(key, value) {
      map.set(key, String(value));
    },
    removeItem(key) {
      map.delete(key);
    },
  };
}

const localMemoryFallback = createMemoryStorage(memoryLocalStorage);
const sessionMemoryFallback = createMemoryStorage(memorySessionStorage);

export function safeGetLocalStorage() {
  try {
    const storage = window.localStorage;
    storage.getItem("__storage_probe__");
    return storage;
  } catch (error) {
    warnStorageOnce("localStorage", error);
    return localMemoryFallback;
  }
}

export function safeGetSessionStorage() {
  try {
    const storage = window.sessionStorage;
    storage.getItem("__storage_probe__");
    return storage;
  } catch (error) {
    warnStorageOnce("sessionStorage", error);
    return sessionMemoryFallback;
  }
}

export function safeLocalStorageGet(key, defaultValue = null) {
  try {
    const value = safeGetLocalStorage().getItem(key);
    return value == null ? defaultValue : value;
  } catch {
    return defaultValue;
  }
}

export function safeLocalStorageSet(key, value) {
  try {
    safeGetLocalStorage().setItem(key, value);
    return true;
  } catch {
    return false;
  }
}

export function safeLocalStorageRemove(key) {
  try {
    safeGetLocalStorage().removeItem(key);
    return true;
  } catch {
    return false;
  }
}

export function safeSessionStorageGet(key, defaultValue = null) {
  try {
    const value = safeGetSessionStorage().getItem(key);
    return value == null ? defaultValue : value;
  } catch {
    return defaultValue;
  }
}

export function safeSessionStorageSet(key, value) {
  try {
    safeGetSessionStorage().setItem(key, value);
    return true;
  } catch {
    return false;
  }
}

export function safeSessionStorageRemove(key) {
  try {
    safeGetSessionStorage().removeItem(key);
    return true;
  } catch {
    return false;
  }
}
