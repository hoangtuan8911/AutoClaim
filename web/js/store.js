import { initializeApp, getApps } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-app.js";
import { getDatabase, ref, get, set } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-database.js";
import { firebaseConfig } from "./firebase-config.js";

function db() {
  const app = getApps()[0] || initializeApp(firebaseConfig);
  return getDatabase(app);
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

export async function loadAccountData(uid) {
  const [settings, claimHistory, otHistory, claimTemplate, otTemplate] = await Promise.all([
    readJson("autoclaim/settings/" + uid, null),
    readJson("autoclaim/claim_history/" + uid, []),
    readJson("autoclaim/ot_history/" + uid, []),
    readJson("autoclaim/templates/" + uid + "/claim", null),
    readJson("autoclaim/templates/" + uid + "/ot", null),
  ]);
  let tracking = [];
  let trackingError = "";
  try {
    const loaded = await readJson("autoclaim/tracking/" + uid, []);
    tracking = Array.isArray(loaded) ? loaded : [];
  } catch {
    trackingError = "Chưa đọc được khoản theo dõi. Cần mở quyền nhánh tracking trên Firebase.";
  }
  return {
    settings,
    claimHistory: Array.isArray(claimHistory) ? claimHistory : [],
    otHistory: Array.isArray(otHistory) ? otHistory : [],
    claimTemplate,
    otTemplate,
    tracking,
    trackingError,
  };
}

export async function saveSettings(uid, settings) {
  await writeJson("autoclaim/settings/" + uid, settings);
}

export async function saveClaimHistory(uid, items) {
  await writeJson("autoclaim/claim_history/" + uid, items);
}

export async function saveOtHistory(uid, items) {
  await writeJson("autoclaim/ot_history/" + uid, items);
}

export async function saveTemplate(uid, kind, fileRecord) {
  await writeJson("autoclaim/templates/" + uid + "/" + kind, fileRecord);
}

export async function clearTemplate(uid, kind) {
  await set(ref(db(), "autoclaim/templates/" + uid + "/" + kind), null);
}

export async function saveTracking(uid, items) {
  await writeJson("autoclaim/tracking/" + uid, items);
}
