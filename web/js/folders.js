const DB_NAME = "autoclaim-folders";
const STORE = "handles";

function openDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, 1);
    req.onupgradeneeded = () => req.result.createObjectStore(STORE);
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function idbGet(key) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, "readonly");
    const req = tx.objectStore(STORE).get(key);
    req.onsuccess = () => resolve(req.result || null);
    req.onerror = () => reject(req.error);
  });
}

async function idbSet(key, value) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, "readwrite");
    tx.objectStore(STORE).put(value, key);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

async function idbDelete(key) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, "readwrite");
    tx.objectStore(STORE).delete(key);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

export function supportsFolders() {
  return typeof window.showDirectoryPicker === "function";
}

export async function pickFolder() {
  return window.showDirectoryPicker({ mode: "readwrite" });
}

export async function rememberFolder(kind, handle) {
  await idbSet(kind, handle);
}

export async function readCsaDates() {
  return await idbGet("csa-dates") || {};
}

export async function rememberCsaDates(dates) {
  await idbSet("csa-dates", { ...await readCsaDates(), ...dates });
}

export async function readServiceDates() {
  return await idbGet("csa-service-dates") || {};
}

export async function rememberServiceDates(dates) {
  await idbSet("csa-service-dates", { ...await readServiceDates(), ...dates });
}

export async function restoreFolder(kind) {
  const handle = await idbGet(kind);
  if (!handle) return null;
  const mode = kind === "csa" ? "read" : "readwrite";
  const perm = await handle.queryPermission({ mode });
  if (perm === "granted") return handle;
  return handle;
}

export async function ensurePermission(handle, write) {
  if (!handle) return false;
  const mode = write ? "readwrite" : "read";
  let perm = await handle.queryPermission({ mode });
  if (perm === "granted") return true;
  perm = await handle.requestPermission({ mode });
  return perm === "granted";
}

export async function walkPdfs(dirHandle, prefix = "") {
  const found = [];
  for await (const [name, handle] of dirHandle.entries()) {
    const path = prefix ? prefix + "/" + name : name;
    if (handle.kind === "directory") {
      found.push(...await walkPdfs(handle, path));
    } else if (handle.kind === "file" && name.toLowerCase().endsWith(".pdf")) {
      const file = await handle.getFile();
      found.push({ name, path, file, created: new Date(file.lastModified) });
    }
  }
  return found;
}

export async function listChildNames(dirHandle) {
  const names = [];
  if (!dirHandle) return names;
  for await (const [name, handle] of dirHandle.entries()) {
    if (handle.kind === "directory") names.push(name);
  }
  return names;
}

export async function getDirectory(parent, name, create) {
  return parent.getDirectoryHandle(name, { create: Boolean(create) });
}

export async function getNestedDirectory(root, parts, create) {
  let dir = root;
  for (const part of parts) dir = await getDirectory(dir, part, create);
  return dir;
}

export async function fileExists(dirHandle, name) {
  try {
    await dirHandle.getFileHandle(name, { create: false });
    return true;
  } catch {
    return false;
  }
}

export async function writeFile(dirHandle, name, bytes) {
  const fileHandle = await dirHandle.getFileHandle(name, { create: true });
  const writable = await fileHandle.createWritable();
  await writable.write(bytes);
  await writable.close();
}

export async function readSavedFile(rootHandle, parts, name) {
  if (!rootHandle) throw new Error("Chưa đọc được file trong thư mục.");
  let dir = rootHandle;
  for (const part of parts || []) dir = await dir.getDirectoryHandle(part);
  const fileHandle = await dir.getFileHandle(name, { create: false });
  const file = await fileHandle.getFile();
  return new Uint8Array(await file.arrayBuffer());
}

export async function removeDirectory(parent, name) {
  await parent.removeEntry(name, { recursive: true });
}

export async function forgetFolder(kind) {
  await idbDelete(kind);
}

export async function directoryExists(parent, name) {
  try {
    await parent.getDirectoryHandle(name, { create: false });
    return true;
  } catch {
    return false;
  }
}

async function openReadableDirectory(parent, name, create) {
  const dir = await parent.getDirectoryHandle(name, { create: Boolean(create) });
  const iterator = dir.entries();
  await iterator.next();
  return dir;
}

export async function openCsaDest(parent, create, name = "CSA") {
  if (!parent) return null;
  try {
    return await openReadableDirectory(parent, name, false);
  } catch {
    /* missing or not readable, including a junction the browser cannot open */
  }
  const csaExists = await directoryExists(parent, name);
  if (!csaExists && create) {
    try {
      return await openReadableDirectory(parent, name, true);
    } catch {
      /* create failed */
    }
  }
  try {
    return await openReadableDirectory(parent, name + "_sync", Boolean(create));
  } catch {
    if (!create) return null;
  }
  return parent.getDirectoryHandle(name + "_sync", { create: true });
}

async function copyDirectory(source, dest) {
  for await (const [name, handle] of source.entries()) {
    if (handle.kind === "directory") {
      const child = await dest.getDirectoryHandle(name, { create: true });
      await copyDirectory(handle, child);
    } else {
      const file = await handle.getFile();
      await writeFile(dest, name, new Uint8Array(await file.arrayBuffer()));
    }
  }
}

export async function backupDirectory(parent, name, backupName) {
  const source = await parent.getDirectoryHandle(name, { create: false });
  const dest = await parent.getDirectoryHandle(backupName, { create: true });
  await copyDirectory(source, dest);
  await parent.removeEntry(name, { recursive: true });
}

export async function findClaimDates(outputHandle, tag) {
  const dates = [];
  if (!outputHandle) return dates;
  async function consider(folderName, dir) {
    if (!/^\d{8}$/.test(folderName)) return;
    try {
      for await (const [name, handle] of dir.entries()) {
        if (handle.kind === "file" && name.startsWith("Claim_Summary_" + tag) && name.toLowerCase().endsWith(".xlsx")) {
          dates.push(folderName);
          break;
        }
      }
    } catch {
      /* no summary */
    }
  }
  try {
    const tagDir = await outputHandle.getDirectoryHandle(tag);
    for await (const [name, handle] of tagDir.entries()) {
      if (handle.kind === "directory") await consider(name, handle);
    }
  } catch {
    /* no tag folder */
  }
  for await (const [name, handle] of outputHandle.entries()) {
    if (handle.kind === "directory") await consider(name, handle);
  }
  return dates.sort();
}

export function downloadBytes(filename, bytes, mime) {
  const blob = new Blob([bytes], { type: mime || "application/octet-stream" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
