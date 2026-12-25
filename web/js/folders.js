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

// Newer Android browsers have the folder picker too, but the claim steps need a computer.
export function isPhone(nav = navigator) {
  return /Android|iPhone|iPad|iPod|Mobile/i.test(nav.userAgent) || (/Macintosh/.test(nav.userAgent) && nav.maxTouchPoints > 1);
}

export function supportsFolders() {
  return !isPhone() && typeof window.showDirectoryPicker === "function";
}

export async function pickFolder() {
  return window.showDirectoryPicker({ id: "output", mode: "readwrite" });
}

// Not <input type="file">: that shares one last-used folder with the CSA picker.
// It cannot open files under AppData, so templates can also be dropped in.
export async function pickFiles(id, description, accept, multiple = false) {
  try {
    const handles = await window.showOpenFilePicker({ id, multiple, types: [{ description, accept }] });
    return await Promise.all(handles.map((handle) => handle.getFile()));
  } catch (error) {
    if (error?.name === "AbortError") return [];
    throw error;
  }
}

// A web page cannot start Windows Explorer; the open-file dialog can start in a given folder.
export async function browseFolder(rootHandle, parts) {
  const dir = await getNestedDirectory(rootHandle, parts || [], false);
  try {
    const [handle] = await window.showOpenFilePicker({ startIn: dir });
    return await handle.getFile();
  } catch (error) {
    if (error?.name === "AbortError") return null;
    throw error;
  }
}

export async function rememberFolder(kind, handle) {
  await idbSet(kind, handle);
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
