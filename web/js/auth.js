import { initializeApp } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-app.js";
import {
  getAuth,
  createUserWithEmailAndPassword,
  signInWithEmailAndPassword,
  signOut,
  updatePassword,
  indexedDBLocalPersistence,
  onAuthStateChanged,
  setPersistence,
  browserLocalPersistence,
  inMemoryPersistence,
} from "https://www.gstatic.com/firebasejs/11.0.2/firebase-auth.js";
import { firebaseConfig } from "./firebase-config.js";
import { loginEmail, loginPath, loginRecord, normalizeLogin, newPasswordProblem, registerProblems, RESET_PASSWORD } from "./claim-logic.js";
import { readJson, writeTogether, packJson, permissionDenied } from "./store.js";

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);

export function watchAuth(callback) {
  return onAuthStateChanged(auth, callback);
}

const REMEMBER_KEY = "autoclaim-remember-login";
const REMEMBER_COOKIE = "autoclaim_remember";

// localStorage is shared by every page on this site address and can be full, so the mark is
// also a cookie. It holds no login name because cookies are sent to the web host.
function markRemembered(remember) {
  document.cookie = REMEMBER_COOKIE + "=1; path=" + location.pathname + "; SameSite=Strict; max-age=" + (remember ? 34560000 : 0);
  try {
    if (remember) localStorage.setItem(REMEMBER_KEY, "1");
    else localStorage.removeItem(REMEMBER_KEY);
  } catch {
    // The cookie is enough.
  }
}

export function hasRememberedLogin() {
  let saved = null;
  try {
    saved = localStorage.getItem(REMEMBER_KEY);
  } catch {
    // The cookie is enough.
  }
  return Boolean(saved) || document.cookie.split("; ").includes(REMEMBER_COOKIE + "=1");
}

// Only a login that ticked "Ghi nhớ đăng nhập" survives a reload.
async function restoreSession() {
  await auth.authStateReady();
  if (hasRememberedLogin() && auth.currentUser) {
    markRemembered(true);
    return { user: auth.currentUser };
  }
  markRemembered(false);
  await setPersistence(auth, inMemoryPersistence);
  if (auth.currentUser) await signOut(auth);
  return null;
}

export const restoredSession = restoreSession();

async function startSession() {
  await restoredSession.catch(() => null);
  markRemembered(false);
  await setPersistence(auth, inMemoryPersistence);
}

function databaseWorks() {
  return new Promise((resolve) => {
    try {
      const request = indexedDB.open("autoclaim-probe");
      request.onsuccess = () => {
        request.result.close();
        resolve(true);
      };
      request.onerror = () => resolve(false);
    } catch {
      resolve(false);
    }
  });
}

function localStorageWorks() {
  try {
    localStorage.setItem("autoclaim-probe", "x".repeat(10000));
    localStorage.removeItem("autoclaim-probe");
    return true;
  } catch {
    return false;
  }
}

// Runs after the sign-in worked, so a full or blocked storage can't turn it into a failure.
// Firebase can't leave a storage that fails, so check each one before handing it over.
async function rememberSession() {
  const persistence = (await databaseWorks()) ? indexedDBLocalPersistence : localStorageWorks() ? browserLocalPersistence : null;
  if (!persistence) return false;
  try {
    await setPersistence(auth, persistence);
    markRemembered(true);
    return true;
  } catch (error) {
    console.warn("Remember login failed", error);
    return false;
  }
}

async function readLogin(key) {
  return loginRecord(await readJson(loginPath(key), null), key);
}

export function spareEmail(key) {
  return loginEmail(key + "+" + Date.now().toString(36));
}

export async function registerAccount(login, password, confirm, remember = false, display = "") {
  const problems = registerProblems(login, password, confirm);
  if (!String(display).trim()) problems.push("Nhập tên hiển thị.");
  if (problems.length) return { ok: false, message: problems[0] };
  const key = normalizeLogin(login);
  const record = await readLogin(key);
  if (record && !record.gone) return { ok: false, message: "Tên đăng nhập đã có." };
  try {
    await startSession();
    // The sign-in email of a deleted account stays taken, so its login name continues on a new one.
    const email = record ? spareEmail(key) : loginEmail(key);
    const cred = await createUserWithEmailAndPassword(auth, email, password);
    await writeTogether({
      [loginPath(key)]: record ? packJson({ uid: cred.user.uid, email }) : cred.user.uid,
      ["autoclaim/users/" + cred.user.uid]: packJson({ login: key, display: String(display).trim() }),
    });
    return { ok: true, user: cred.user, login: key, notRemembered: remember && !(await rememberSession()) };
  } catch (error) {
    if (error && error.code === "auth/email-already-in-use") {
      return { ok: false, message: "Tên đăng nhập đã có." };
    }
    return { ok: false, message: "Không tạo được tài khoản. " + (error.message || "") };
  }
}

// What the admin did to this account. Rules without these branches deny the read: then nothing was done.
export async function accountStatus(uid) {
  const read = (path) => readJson(path, null).catch((error) => {
    if (permissionDenied(error)) return null;
    throw error;
  });
  const [disabled, mustChange, profile] = await Promise.all([
    read("autoclaim/disabled/" + uid),
    read("autoclaim/must_change/" + uid),
    read("autoclaim/users/" + uid),
  ]);
  return { disabled: Boolean(disabled), mustChange: Boolean(mustChange), profile: profile || {} };
}

export async function replaceResetPassword(password, confirm) {
  const problem = newPasswordProblem(password, confirm);
  if (problem) return problem;
  const user = auth.currentUser;
  try {
    try {
      await updatePassword(user, password);
    } catch (error) {
      if (error?.code !== "auth/requires-recent-login") throw error;
      await signInWithEmailAndPassword(auth, user.email, RESET_PASSWORD);
      await updatePassword(auth.currentUser, password);
    }
    await writeTogether({ ["autoclaim/must_change/" + user.uid]: null });
    return "";
  } catch {
    return "Chưa đổi được mật khẩu. Kiểm tra mạng rồi thử lại.";
  }
}

export async function loginAccount(login, password, remember = false) {
  const key = normalizeLogin(login);
  if (!key || !password) return { ok: false, message: "Sai tên đăng nhập hoặc mật khẩu." };
  try {
    const record = await readLogin(key);
    if (record?.gone) return { ok: false, message: "Tài khoản này đã bị xóa. Liên hệ người quản trị." };
    await startSession();
    const cred = await signInWithEmailAndPassword(auth, record?.email || loginEmail(key), password);
    return { ok: true, user: cred.user, login: key, notRemembered: remember && !(await rememberSession()) };
  } catch (error) {
    if (error?.code === "auth/network-request-failed") return { ok: false, message: "Không kết nối được máy chủ. Kiểm tra mạng rồi thử lại." };
    if (error?.code === "auth/too-many-requests") return { ok: false, message: "Thử sai nhiều lần. Đợi vài phút rồi thử lại." };
    if (!String(error?.code).startsWith("auth/")) return { ok: false, message: "Không kết nối được máy chủ. Kiểm tra mạng rồi thử lại." };
    return { ok: false, message: "Sai tên đăng nhập hoặc mật khẩu." };
  }
}

export async function logoutAccount() {
  markRemembered(false);
  await signOut(auth);
}
