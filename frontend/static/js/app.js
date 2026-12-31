// Single page app: each "page" is a function chosen by the #hash in the address bar.
const app = document.getElementById("app"), nav = document.getElementById("nav");
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const CATEGORIES = ["Electronics", "Appliance", "Mobile", "Computer", "Furniture", "Vehicle", "Other"];
const localDate = () => {
  const now = new Date();
  const pad = value => String(value).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
};

function toast(message, error) {
  const t = document.getElementById("toast");
  t.textContent = message; t.className = error ? "error" : ""; t.style.display = "block";
  clearTimeout(t.timer); t.timer = setTimeout(() => t.style.display = "none", 4000);
}

async function api(url, method = "GET", body) {
  const file = body instanceof FormData;
  const res = await fetch("/api" + url, { method, body: file ? body : body && JSON.stringify(body),
    headers: body && !file ? { "Content-Type": "application/json" } : {} });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const d = data.detail;
    const message = Array.isArray(d) ? d.map(e => `${e.loc.at(-1)}: ${e.msg}`).join(", ") : d || "Request failed";
    if (res.status === 401 && url !== "/login") location.hash = "login";
    toast(message, true); throw new Error(message);
  }
  return data;
}

// Run an action, show its message, then redraw or move to another page.
async function act(promise, next) {
  const data = await promise;
  toast(data.message || "Saved");
  if (next && location.hash !== "#" + next) location.hash = next; else render();
}

const input = (name, label, value = "", type = "text", extra = "") =>
  `<label>${label}<input name="${name}" type="${type}" value="${esc(value)}" ${extra}></label>`;
const select = (name, label, options, value) =>
  `<label>${label}<select name="${name}">${options.map(o => `<option ${o === value ? "selected" : ""}>${o}</option>`).join("")}</select></label>`;
const card = p => `<a class="card ${p.reminder === 7 ? "urgent" : ""}" href="#product/${p.id}"><h3>${esc(p.name)}</h3>
  <div class="muted">${esc(p.brand)} ${esc(p.model)}</div><div>Expires ${p.expiry_date}</div>
  <b class="${p.status}">${p.status === "expired" ? "Expired" : p.days_left + " days left"}</b>
  ${p.reminder ? `<div class="expiring">${p.reminder}-day reminder</div>` : ""}</a>`;
const grid = list => list.length ? `<div class="grid">${list.map(card).join("")}</div>`
  : `<p class="muted">Nothing here yet. <a href="#add">Add a product</a></p>`;

function onSubmit(id, handler) {
  document.getElementById(id).onsubmit = e => {
    e.preventDefault();
    handler(Object.fromEntries(new FormData(e.target)), e.target);
  };
}

const pages = {
  home() {
    app.innerHTML = `<div class="hero"><h1>Never miss a warranty date again</h1>
      <p class="muted">Keep your products, bills and service records in one place, and see what expires next.</p>
      <p class="row"><a class="btn" href="#register">Create account</a><a href="#login">Log in</a></p></div>`;
  },
  login() { authPage("login", "Log in"); },
  register() { authPage("register", "Create account"); },

  async dashboard() {
    const list = await api("/products");
    const count = s => list.filter(p => p.status === s).length;
    const stats = [["Total products", list.length, ""], ["Active", count("active"), "active"],
      ["Expiring soon", count("expiring"), "expiring"], ["Expired", count("expired"), "expired"]];
    app.innerHTML = `<h1>Dashboard</h1><div class="grid">${stats.map(([t, n, c]) =>
      `<div class="card"><div class="muted">${t}</div><div class="num ${c}">${n}</div></div>`).join("")}</div>
      <div class="card chart"><canvas id="chart"></canvas></div>
      <h2>Upcoming expiry reminders</h2>${grid(list.filter(p => p.reminder).sort((a, b) => a.days_left - b.days_left))}
      <h2>Recently added</h2>${grid(list.slice(0, 4))}`;
    new Chart(document.getElementById("chart"), { type: "doughnut",
      data: { labels: ["Active", "Expiring soon", "Expired"], datasets: [{ borderWidth: 0,
        data: [count("active"), count("expiring"), count("expired")], backgroundColor: ["#22C55E", "#F59E0B", "#EF4444"] }] },
      options: { maintainAspectRatio: false, plugins: { legend: { labels: { color: "#F8FAFC" } } } } });
  },

  add() { productForm(); },
  async edit(id) { productForm(await api("/products/" + id)); },

  async products() {
    const list = await api("/products");
    app.innerHTML = `<h1>My products</h1><div class="row">
      <input id="q" placeholder="Search name, brand or model" aria-label="Search">
      <select id="cat" aria-label="Category"><option value="">All categories</option>${CATEGORIES.map(c => `<option>${c}</option>`).join("")}</select>
      <select id="st" aria-label="Status"><option value="">All statuses</option><option>active</option><option>expiring</option><option>expired</option></select>
      <select id="sort" aria-label="Sort"><option value="purchase_date">Newest purchase</option><option value="expiry_date">Earliest expiry</option></select></div><div id="list"></div>`;
    const [q, cat, st, sort] = ["q", "cat", "st", "sort"].map(i => document.getElementById(i));
    const draw = () => {
      const found = list.filter(p => `${p.name} ${p.brand} ${p.model}`.toLowerCase().includes(q.value.toLowerCase())
        && (!cat.value || p.category === cat.value) && (!st.value || p.status === st.value));
      found.sort((a, b) => a[sort.value].localeCompare(b[sort.value]) * (sort.value === "purchase_date" ? -1 : 1));
      document.getElementById("list").innerHTML = grid(found);
    };
    [q, cat, st, sort].forEach(el => el.oninput = draw); draw();
  },

  async product(id) {
    const p = await api("/products/" + id);
    const info = [["Category", p.category], ["Brand", p.brand], ["Model", p.model], ["Serial", p.serial],
      ["Purchased", p.purchase_date], ["Price (₹)", p.price], ["Warranty", `${p.duration} ${p.unit}`],
      ["Expires", p.expiry_date], ["Seller", p.seller], ["Notes", p.notes]];
    app.innerHTML = `<h1>${esc(p.name)}</h1><p class="${p.status}">${p.status}, ${p.days_left} days</p>
      <div class="card">${info.map(([k, v]) => `<div><span class="muted">${k}:</span> ${esc(v ?? "")}</div>`).join("")}</div>
      <p class="row"><a class="btn" href="#edit/${id}">Edit product</a><a class="btn" href="#service/${id}">Service history</a>
      <a class="btn" href="/api/reports?product_id=${id}">Download report</a><button class="danger" id="del">Delete product</button></p>
      <h2>Bills and documents</h2>${p.documents.map(d => `<p class="row">${esc(d.filename)}
        <a href="/api/documents/${d.id}" target="_blank">View</a><a href="/api/documents/${d.id}?download=true">Download</a>
        <button class="danger" data-doc="${d.id}">Delete</button></p>`).join("") || "<p class='muted'>No bill uploaded.</p>"}
      <form id="up" class="narrow"><label>PDF, JPG or PNG, up to 5 MB<input type="file" name="file" accept=".pdf,.jpg,.jpeg,.png" required></label><button>Upload bill</button></form>`;
    document.getElementById("del").onclick = () => confirm("Delete this product and its records?") && act(api("/products/" + id, "DELETE"), "products");
    app.querySelectorAll("[data-doc]").forEach(b => b.onclick = () => confirm("Delete this file?") && act(api("/documents/" + b.dataset.doc, "DELETE")));
    onSubmit("up", (_, form) => act(api(`/products/${id}/documents`, "POST", new FormData(form))));
  },

  async service(id) {
    if (!id) {
      const list = await api("/products");
      app.innerHTML = `<h1>Service history</h1><p>Choose a product.</p><div class="grid">${list.map(p =>
        `<a class="card" href="#service/${p.id}">${esc(p.name)}</a>`).join("")}</div>`;
      return;
    }
    const p = await api("/products/" + id);
    app.innerHTML = `<h1>Service history: ${esc(p.name)}</h1>${p.services.map(s => `<div class="card">
      <b>${s.service_date}, ${esc(s.centre)}</b><div>${esc(s.description)}</div>
      <div class="muted">₹${s.cost}, ${s.status}. ${esc(s.notes)}</div>
      <p class="row"><button data-edit="${s.id}">Edit</button><button class="danger" data-del="${s.id}">Delete</button></p></div>`).join("<br>") || "<p class='muted'>No records yet.</p>"}
      <h2 id="ft">Add a service record</h2><form id="sf">${input("service_date", "Service date", "", "date", "required")}
      ${input("centre", "Service centre", "", "text", "required")}${input("description", "Repair description", "", "text", "required")}
      ${input("cost", "Repair cost (₹)", 0, "number", "min=0 step=0.01")}${select("status", "Status", ["Pending", "In progress", "Completed"])}
      ${input("notes", "Notes")}<button>Save record</button></form>`;
    let editing = null;
    const form = document.getElementById("sf"), base = `/products/${id}/services`;
    app.querySelectorAll("[data-edit]").forEach(b => b.onclick = () => {
      const s = p.services.find(x => x.id == b.dataset.edit); editing = s.id;
      [...form.elements].forEach(el => el.name && (el.value = s[el.name] ?? ""));
      document.getElementById("ft").textContent = "Edit service record"; form.scrollIntoView();
    });
    app.querySelectorAll("[data-del]").forEach(b => b.onclick = () => confirm("Delete this record?") && act(api(`${base}/${b.dataset.del}`, "DELETE")));
    onSubmit("sf", data => act(api(editing ? `${base}/${editing}` : base, editing ? "PUT" : "POST", { ...data, cost: data.cost || 0 })));
  },

  async reminders() {
    const list = (await api("/products")).sort((a, b) => a.days_left - b.days_left);
    app.innerHTML = "<h1>Warranty reminders</h1>" + [["expiring", "Expiring within 30 days"], ["active", "Active"], ["expired", "Expired"]]
      .map(([s, t]) => `<h2 class="${s}">${t}</h2>${grid(list.filter(p => p.status === s))}`).join("");
  },

  async reports() {
    const list = await api("/products");
    app.innerHTML = `<h1>Reports</h1><p><a class="btn" href="/api/reports">Download full report</a></p>
      ${list.map(p => `<p class="row">${esc(p.name)}<a href="/api/reports?product_id=${p.id}">Download PDF</a></p>`).join("")}`;
  },

  async profile() {
    const me = await api("/me");
    app.innerHTML = `<h1>Profile and settings</h1><p class="muted">${esc(me.email)}</p><form id="pf" class="narrow">
      ${input("name", "Name", me.name, "text", "required")}${input("current_password", "Current password", "", "password")}
      ${input("new_password", "New password (leave empty to keep)", "", "password", "minlength=8")}<button>Save changes</button></form>`;
    onSubmit("pf", data => act(api("/me", "PUT", data)));
  }
};

function authPage(kind, title) {
  app.innerHTML = `<section class="auth-page"><h1>${title}</h1><form id="af" class="narrow">
    ${kind === "register" ? input("name", "Name", "", "text", "required minlength=2") : ""}
    ${input("email", "Email", "", "email", "required")}${input("password", "Password", "", "password", "required minlength=8")}
    <button>${title}</button></form><p><a href="#${kind === "login" ? "register" : "login"}">${kind === "login" ? "Create an account" : "I already have an account"}</a></p></section>`;
  onSubmit("af", data => act(api("/" + kind, "POST", data), "dashboard"));
}

function productForm(p = {}) {
  const today = localDate();
  app.innerHTML = `<h1>${p.id ? "Edit" : "Add"} product</h1><form id="prf">
    ${input("name", "Product name", p.name, "text", "required")}${select("category", "Category", CATEGORIES, p.category)}
    ${input("brand", "Brand", p.brand)}${input("model", "Model number", p.model)}${input("serial", "Serial number", p.serial)}
    ${input("purchase_date", "Purchase date", p.purchase_date, "date", `required max=${today}`)}
    ${input("price", "Price (₹, optional)", p.price, "number", "min=0 step=0.01")}
    ${input("duration", "Warranty duration", p.duration ?? 1, "number", "required min=1 max=600")}
    ${select("unit", "Duration unit", ["years", "months"], p.unit)}${input("seller", "Seller or shop", p.seller)}
    ${input("notes", "Notes", p.notes)}<button>Save product</button></form>`;
  onSubmit("prf", async data => {
    const saved = await api(p.id ? "/products/" + p.id : "/products", p.id ? "PUT" : "POST", { ...data, price: data.price || null });
    toast(p.id ? "Product updated" : "Product added, expires " + saved.expiry_date);
    location.hash = "product/" + (p.id || saved.id);
  });
}

async function render() {
  const [page, id] = (location.hash.slice(1) || "home").split("/");
  const open = ["home", "login", "register"].includes(page);
  const links = [["dashboard", "Dashboard"], ["add", "Add product"], ["products", "My products"], ["service", "Service history"],
    ["reminders", "Reminders"], ["reports", "Reports"], ["profile", "Profile"]];
  nav.innerHTML = open ? "" : links.map(([h, t]) => `<a href="#${h}" class="${h === page ? "on" : ""}">${t}</a>`).join("") + `<a href="#home" id="out">Log out</a>`;
  const out = document.getElementById("out");
  if (out) out.onclick = event => {
    event.preventDefault();
    api("/logout", "POST").then(() => {
      toast("Logged out");
      location.hash = "home";
    });
  };
  try { await (pages[page] || pages.home)(id); } catch (e) { console.error(e); }
}
window.onhashchange = render; render();
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => navigator.serviceWorker.register("/static/service-worker.js").catch(console.error));
}
