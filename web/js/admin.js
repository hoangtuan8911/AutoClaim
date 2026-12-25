import { initializeApp, deleteApp } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-app.js";
import { getAuth, createUserWithEmailAndPassword, setPersistence, inMemoryPersistence } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-auth.js";
import { firebaseConfig } from "./firebase-config.js";
import { ADMIN_LOGIN, RESET_PASSWORD, loginPath } from "./claim-logic.js";
import { spareEmail } from "./auth.js";
import { readRaw, writeTogether, packJson } from "./store.js";

const DATA_BRANCHES = ["settings", "claim_history", "ot_history", "tracking", "templates"];

export async function listAccounts() {
  const [users, waiting] = await Promise.all([readRaw("autoclaim/users"), readRaw("autoclaim/must_change")]);
  return Object.entries(users || {}).map(([uid, saved]) => {
    const profile = saved?._json ? JSON.parse(saved._json) : saved;
    return { uid, login: profile?.login || "", display: profile?.display || "", mustChange: Boolean(waiting?.[uid]) };
  }).sort((a, b) => a.login.localeCompare(b.login));
}

// A page can't change someone else's password. The login name moves to a new sign-in
// with the default password, the data moves along, and the old sign-in is locked.
export async function resetAccount(account) {
  if (account.login === ADMIN_LOGIN) throw new Error("admin");
  const email = spareEmail(account.login);
  const side = initializeApp(firebaseConfig, "reset-" + Date.now());
  let uid;
  try {
    const sideAuth = getAuth(side);
    await setPersistence(sideAuth, inMemoryPersistence);
    uid = (await createUserWithEmailAndPassword(sideAuth, email, RESET_PASSWORD)).user.uid;
  } finally {
    await deleteApp(side);
  }
  const values = {
    [loginPath(account.login)]: packJson({ uid, email }),
    ["autoclaim/users/" + uid]: packJson({ login: account.login, display: account.display }),
    ["autoclaim/users/" + account.uid]: null,
    ["autoclaim/must_change/" + uid]: true,
    ["autoclaim/must_change/" + account.uid]: null,
    ["autoclaim/disabled/" + account.uid]: true,
  };
  await Promise.all(DATA_BRANCHES.map(async (branch) => {
    values["autoclaim/" + branch + "/" + uid] = await readRaw("autoclaim/" + branch + "/" + account.uid);
    values["autoclaim/" + branch + "/" + account.uid] = null;
  }));
  await writeTogether(values);
}

export async function deleteAccount(account) {
  if (account.login === ADMIN_LOGIN) throw new Error("admin");
  const values = {
    [loginPath(account.login)]: packJson({ gone: true }),
    ["autoclaim/users/" + account.uid]: null,
    ["autoclaim/must_change/" + account.uid]: null,
    ["autoclaim/disabled/" + account.uid]: true,
  };
  for (const branch of DATA_BRANCHES) values["autoclaim/" + branch + "/" + account.uid] = null;
  await writeTogether(values);
}
