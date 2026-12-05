const $ = id => document.getElementById(id);
let memory = {};
function load(key, fallback) {
  try { const v = localStorage.getItem(key); if (v) return JSON.parse(v); } catch (e) {}
  return key in memory ? memory[key] : fallback;
}
function save(key, value) {
  memory[key] = value;
  try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) {}
}
const esc = s => String(s).replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";");

async function hash(text) {
  if (!(window.crypto && crypto.subtle)) return btoa(unescape(encodeURIComponent(text)));
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return Array.from(new Uint8Array(buf), b => b.toString(16).padStart(2, "0")).join("");
}

let users = load("lt_users", {});
let current = load("lt_current", null);
let signup = false, editId = null;

function authMode(isSignup) {
  signup = isSignup;
  $("authTitle").textContent = signup ? "Create Account" : "Welcome Back!";
  $("authBtn").textContent = signup ? "Sign Up" : "Login";
  $("swText").textContent = signup ? "Already have an account?" : "Don't have an account?";
  $("sw").textContent = signup ? "Login" : "Sign Up";
  $("name").hidden = !signup;
  $("name").required = signup;
  $("err").textContent = "";
  $("authForm").reset();
  $("pass").type = "password";
}
$("sw").onclick = () => authMode(!signup);
$("show").onchange = e => $("pass").type = e.target.checked ? "text" : "password";

$("authForm").onsubmit = async e => {
  e.preventDefault();
  const email = $("email").value.trim().toLowerCase();
  const pass = await hash($("pass").value);
  if (signup) {
    const name = $("name").value.trim();
    if (!name) return $("err").textContent = "Please enter your name";
    if (users[email]) return $("err").textContent = "An account with this email already exists";
    users[email] = { name, pass, joined: new Date().toLocaleDateString("en-GB"), tasks: [] };
    save("lt_users", users);
  } else if (!users[email] || users[email].pass !== pass) {
    return $("err").textContent = "Incorrect email or password";
  }
  current = email;
  save("lt_current", current);
  openApp();
};

function openApp() {
  $("authPage").hidden = true;
  $("bye").hidden = true;
  $("app").hidden = false;
  go("dashboard");
}

function stats() {
  const t = users[current].tasks;
  const done = t.filter(x => x.done).length;
  return { total: t.length, done, pending: t.length - done, pct: t.length ? Math.round(done * 100 / t.length) : 0 };
}

const pages = {
  dashboard() {
    const s = stats();
    const box = (label, value, color) => `<div class="stat" style="background:${color}">${label}<b>${value}</b></div>`;
    return `<h1>Hello, ${esc(users[current].name)}! 👋</h1><p class="sub">Keep learning, keep growing!</p>
    <div class="stats">${box("📘 Total Tasks", s.total, "#e8e2ff")}${box("✅ Completed", s.done, "#ddf6e6")}${box("🕒 Pending", s.pending, "#ffeeda")}${box("📊 Progress", s.pct + "%", "#e0edff")}</div>
    <div class="card">⭐ "Small steps every day lead to big results!" 💜</div>`;
  },
  add() {
    const t = users[current].tasks.find(x => x.id === editId) || { title: "", due: "", priority: "" };
    const opts = ["High", "Medium", "Low"].map(p => `<option ${t.priority === p ? "selected" : ""}>${p}</option>`).join("");
    return `<h1>${editId ? "Edit" : "Add New"} Learning Task</h1><p class="sub">Plan well, learn better.</p>
    <form id="taskForm" class="card narrow">
      <label>Task Title<input id="title" placeholder="e.g. Learn Python Basics" value="${esc(t.title)}" required></label>
      <label>Due Date<input id="due" type="date" value="${esc(t.due)}" required></label>
      <label>Priority<select id="priority" required><option value="">Select Priority</option>${opts}</select></label>
      <button>${editId ? "Save Changes" : "Add Task"}</button>
    </form>`;
  },
  tasks() {
    const rows = users[current].tasks.map((t, i) => {
      const status = t.done ? "Completed" : "Pending";
      return `<tr><td>${i + 1}</td><td>${esc(t.title)}</td><td>${esc(t.due.split("-").reverse().join("-"))}</td>
      <td><span class="tag ${esc(t.priority)}">${esc(t.priority)}</span></td>
      <td><button class="tag ${status}" data-act="toggle" data-id="${t.id}" title="Click to change">${status}</button></td>
      <td><button class="icon" data-act="edit" data-id="${t.id}" title="Edit">✏️</button><button class="icon" data-act="del" data-id="${t.id}" title="Delete">🗑️</button></td></tr>`;
    }).join("");
    return `<div class="top"><h1>My Learning Tasks</h1><button data-act="new">+ Add Task</button></div>
    <div class="card scroll"><table><tr><th>#</th><th>Task Title</th><th>Due Date</th><th>Priority</th><th>Status</th><th>Actions</th></tr>
    ${rows || '<tr><td colspan="6">No tasks yet. Add your first task!</td></tr>'}</table></div>`;
  },
  progress() {
    const s = stats();
    const msg = !s.total ? "Add your first task!" : s.pct === 100 ? "Excellent! All tasks completed!" : "Great Job! Keep Going!";
    return `<h1>Your Learning Progress</h1><p class="sub">Overall progress</p>
    <div class="card row"><div class="donut" style="background:conic-gradient(#25a95a ${s.pct}%,#e9e5f8 0)"><span>${s.pct}%</span></div>
    <div><p>✅ Completed Tasks: <b>${s.done}</b></p><br><p>🕒 Pending Tasks: <b>${s.pending}</b></p><br><p>📘 Total Tasks: <b>${s.total}</b></p></div></div>
    <br><div class="card">🏆 ${msg} 💜</div>`;
  },
  profile() {
    const u = users[current];
    return `<h1>My Profile</h1><br><div class="card row"><div class="big">🧑‍🎓</div>
    <div><p><b>Name:</b> ${esc(u.name)}</p><br><p><b>Email:</b> ${esc(current)}</p><br><p><b>Joined:</b> ${esc(u.joined)}</p><br><button data-act="rename">Edit Name</button></div></div>`;
  }
};

function go(page, id = null) {
  editId = id;
  $("view").innerHTML = pages[page]();
  document.querySelectorAll("nav [data-page]").forEach(b => b.classList.toggle("on", b.dataset.page === page));
  if (page === "add") $("taskForm").onsubmit = e => {
    e.preventDefault();
    const title = $("title").value.trim();
    if (!title) return;
    const data = { title, due: $("due").value, priority: $("priority").value };
    const list = users[current].tasks;
    if (editId) Object.assign(list.find(x => x.id === editId), data);
    else list.push({ id: Date.now(), done: false, ...data });
    save("lt_users", users);
    go("tasks");
  };
}

document.querySelectorAll("nav [data-page]").forEach(b => b.onclick = () => go(b.dataset.page));

$("view").onclick = e => {
  const b = e.target.closest("[data-act]");
  if (!b) return;
  const act = b.dataset.act, id = Number(b.dataset.id), u = users[current];
  if (act === "new") return go("add");
  if (act === "edit") return go("add", id);
  if (act === "rename") {
    const n = prompt("New name:", u.name);
    if (n && n.trim()) u.name = n.trim();
    save("lt_users", users);
    return go("profile");
  }
  if (act === "toggle") { const t = u.tasks.find(x => x.id === id); t.done = !t.done; }
  if (act === "del") {
    if (!confirm("Delete this task?")) return;
    u.tasks = u.tasks.filter(x => x.id !== id);
  }
  save("lt_users", users);
  go("tasks");
};

$("logout").onclick = () => {
  current = null;
  save("lt_current", null);
  $("app").hidden = true;
  $("bye").hidden = false;
};
$("again").onclick = () => {
  $("bye").hidden = true;
  $("authPage").hidden = false;
  authMode(false);
};

authMode(false);
if (current && users[current]) openApp();
