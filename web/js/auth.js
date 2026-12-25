import { initializeApp } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-app.js";
import {
  getAuth,
  createUserWithEmailAndPassword,
  signInWithEmailAndPassword,
  signOut,
  onAuthStateChanged,
  setPersistence,
  browserLocalPersistence,
  inMemoryPersistence,
} from "https://www.gstatic.com/firebasejs/11.0.2/firebase-auth.js";
import { firebaseConfig } from "./firebase-config.js";
import { loginEmail, normalizeLogin, registerProblems } from "./claim-logic.js";
import { readJson, writeJson } from "./store.js";

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);

export function watchAuth(callback) {
  return onAuthStateChanged(auth, callback);
}

const REMEMBER_KEY = "autoclaim-remember-login";

// Only a login that ticked "Ghi nhớ đăng nhập" survives a reload.
async function restoreSession() {
  await auth.authStateReady();
  const login = localStorage.getItem(REMEMBER_KEY);
  if (login && auth.currentUser) return { user: auth.currentUser, login };
  localStorage.removeItem(REMEMBER_KEY);
  await setPersistence(auth, inMemoryPersistence);
  if (auth.currentUser) await signOut(auth);
  return null;
}

export const restoredSession = restoreSession();

export function hasRememberedLogin() {
  return Boolean(localStorage.getItem(REMEMBER_KEY));
}

async function keepSession(remember) {
  await restoredSession.catch(() => null);
  await setPersistence(auth, remember ? browserLocalPersistence : inMemoryPersistence);
}

function markRemembered(login, remember) {
  if (remember) localStorage.setItem(REMEMBER_KEY, login);
  else localStorage.removeItem(REMEMBER_KEY);
}

export async function loginTaken(login) {
  const key = normalizeLogin(login);
  if (!key) return false;
  const found = await readJson("autoclaim/logins/" + encodeURIComponent(key), false);
  return Boolean(found);
}

export async function registerAccount(login, password, confirm, remember = false) {
  const problems = registerProblems(login, password, confirm);
  if (problems.length) return { ok: false, message: problems[0] };
  const key = normalizeLogin(login);
  if (await loginTaken(key)) return { ok: false, message: "Tên đăng nhập đã có." };
  try {
    await keepSession(remember);
    const cred = await createUserWithEmailAndPassword(auth, loginEmail(key), password);
    markRemembered(key, remember);
    await writeJson("autoclaim/logins/" + encodeURIComponent(key), cred.user.uid);
    await writeJson("autoclaim/users/" + cred.user.uid, { login: key, display: String(login).trim() });
    return { ok: true, user: cred.user, login: key };
  } catch (error) {
    if (error && error.code === "auth/email-already-in-use") {
      return { ok: false, message: "Tên đăng nhập đã có." };
    }
    return { ok: false, message: "Không tạo được tài khoản. " + (error.message || "") };
  }
}

export async function loginAccount(login, password, remember = false) {
  const key = normalizeLogin(login);
  if (!key || !password) return { ok: false, message: "Sai tên đăng nhập hoặc mật khẩu." };
  try {
    await keepSession(remember);
    const cred = await signInWithEmailAndPassword(auth, loginEmail(key), password);
    markRemembered(key, remember);
    return { ok: true, user: cred.user, login: key };
  } catch (error) {
    if (error?.code === "auth/network-request-failed") return { ok: false, message: "Không kết nối được máy chủ. Kiểm tra mạng rồi thử lại." };
    if (error?.code === "auth/too-many-requests") return { ok: false, message: "Thử sai nhiều lần. Đợi vài phút rồi thử lại." };
    return { ok: false, message: "Sai tên đăng nhập hoặc mật khẩu." };
  }
}

export async function logoutAccount() {
  localStorage.removeItem(REMEMBER_KEY);
  await signOut(auth);
}
