import { initializeApp, getApps } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-app.js";
import { getDatabase, ref, get, set, update } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-database.js";
import { firebaseConfig } from "./firebase-config.js";

function db() {
  const app = getApps()[0] || initializeApp(firebaseConfig);
  return getDatabase(app);
}

// Opening the connection takes a second or so, so start it before the user signs in.
export function warmDatabase() {
  ref(db());
}

export async function readJson(path, fallback = null) {
  const snap = await get(ref(db(), path));
  if (!snap.exists()) return fallback;
  const value = snap.val();
  if (value && typeof value === "object" && typeof value._json === "string") {
    try {
      return JSON.parse(value._json);
    } catch {
      return fallback;
    }
  }
  return value;
}

export async function writeJson(path, data) {
  const payload = typeof data === "string" ? data : { _json: JSON.stringify(data) };
  await set(ref(db(), path), payload);
}

// All paths are saved together or not at all. null deletes a path.
export async function writeTogether(values) {
  await update(ref(db()), values);
}

export function packJson(data) {
  return { _json: JSON.stringify(data) };
}

export async function readRaw(path) {
  return (await get(ref(db(), path))).val();
}

export function permissionDenied(error) {
  return /permission[_ ]denied/i.test((error?.code || "") + " " + (error?.message || ""));
}

export async function loadAccountData(uid) {
  let trackingError = "";
  const [settings, claimHistory, otHistory, tracking] = await Promise.all([
    readJson("autoclaim/settings/" + uid, null),
    readJson("autoclaim/claim_history/" + uid, []),
    readJson("autoclaim/ot_history/" + uid, []),
    readTracking(uid).catch(() => {
      trackingError = "Chưa đọc được khoản theo dõi. Cần mở quyền nhánh tracking trên Firebase.";
      return [];
    }),
  ]);
  return {
    settings,
    claimHistory: Array.isArray(claimHistory) ? claimHistory : [],
    otHistory: Array.isArray(otHistory) ? otHistory : [],
    tracking,
    trackingError,
  };
}

export async function saveSettings(uid, settings) {
  await writeJson("autoclaim/settings/" + uid, settings);
}

export async function saveProfile(uid, profile) {
  await writeJson("autoclaim/users/" + uid, profile);
}

export async function saveClaimHistory(uid, items) {
  await writeJson("autoclaim/claim_history/" + uid, items);
}

export async function saveOtHistory(uid, items) {
  await writeJson("autoclaim/ot_history/" + uid, items);
}

export async function clearTemplate(uid, kind) {
  await set(ref(db(), "autoclaim/templates/" + uid + "/" + kind), null);
}

export async function readTracking(uid) {
  const items = await readJson("autoclaim/tracking/" + uid, []);
  return Array.isArray(items) ? items : [];
}

export async function saveTracking(uid, items) {
  await writeJson("autoclaim/tracking/" + uid, items);
}
