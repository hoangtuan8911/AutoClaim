import { initializeApp } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-app.js";
import {
  getAuth,
  createUserWithEmailAndPassword,
  signInWithEmailAndPassword,
  signOut,
  onAuthStateChanged,
  setPersistence,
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

export async function clearRestoredSession() {
  await auth.authStateReady();
  await setPersistence(auth, inMemoryPersistence);
  if (auth.currentUser) await signOut(auth);
}

export async function loginTaken(login) {
  const key = normalizeLogin(login);
  if (!key) return false;
  const found = await readJson("autoclaim/logins/" + encodeURIComponent(key), false);
  return Boolean(found);
}

export async function registerAccount(login, password, confirm) {
  const problems = registerProblems(login, password, confirm);
  if (problems.length) return { ok: false, message: problems[0] };
  const key = normalizeLogin(login);
  if (await loginTaken(key)) return { ok: false, message: "Tên đăng nhập đã có." };
  try {
    const cred = await createUserWithEmailAndPassword(auth, loginEmail(key), password);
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

export async function loginAccount(login, password) {
  const key = normalizeLogin(login);
  if (!key || !password) return { ok: false, message: "Sai tên đăng nhập hoặc mật khẩu." };
  try {
    const cred = await signInWithEmailAndPassword(auth, loginEmail(key), password);
    return { ok: true, user: cred.user, login: key };
  } catch {
    return { ok: false, message: "Sai tên đăng nhập hoặc mật khẩu." };
  }
}

export async function logoutAccount() {
  await signOut(auth);
}
