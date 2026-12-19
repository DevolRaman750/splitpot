// Splitpot web page. Plain JavaScript, no build step.
"use strict";

const state = {
  groupId: null,
  group: null,
  meta: null,
  page: 1,
  pagination: null,
  filters: { from: "", to: "" },
};

const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (response.status === 204) return null;
  const body = await response.json();
  if (!response.ok) {
    const message = (body && body.error && body.error.message) || response.statusText;
    throw new Error(message);
  }
  return body;
}

function memberName(id) {
  const member = state.group.members.find((m) => m.id === id);
  return member ? member.name : `#${id}`;
}

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key === "class") node.className = value;
    else node.setAttribute(key, value);
  }
  for (const child of children) {
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

// -- loading ---------------------------------------------------------------

async function loadGroups() {
  const { groups } = await api("/api/groups");
  const select = $("group-select");
  select.replaceChildren(...groups.map((g) => el("option", { value: g.id }, g.name)));
  if (!groups.length) {
    $("group-name").textContent = "No groups yet";
    $("group-meta").textContent = "Create one with: python -m splitpot seed";
    return;
  }
  const fromUrl = Number(new URLSearchParams(location.search).get("group"));
  state.groupId = groups.some((g) => g.id === fromUrl) ? fromUrl : groups[0].id;
  select.value = String(state.groupId);
  await loadGroup();
}

async function loadGroup() {
  state.group = await api(`/api/groups/${state.groupId}`);
  const g = state.group;
  $("group-name").textContent = g.name;
  $("group-meta").textContent =
    `${g.members.length} members · ${g.expense_count} expenses · ${g.currency}`;
  $("group-total").textContent = g.total_spent_display;
  renderForm();
  await Promise.all([loadBalances(), loadExpenses(), loadActivity()]);
}

async function loadBalances() {
  const { balances } = await api(`/api/groups/${state.groupId}/balances`);
  $("balances").replaceChildren(
    ...balances.map((b) => {
      const label = b.status === "owed" ? "gets back" : b.status === "owes" ? "owes" : "settled up";
      const amount = b.net_display.replace("-", "");
      return el("li", { class: `balance ${b.status}` },
        el("span", { class: "who" }, b.name),
        el("span", { class: "what" }, b.status === "settled" ? label : `${label} ${amount}`));
    }),
  );
}

async function loadExpenses() {
  const params = new URLSearchParams({ page: String(state.page) });
  if (state.filters.from) params.set("from", state.filters.from);
  if (state.filters.to) params.set("to", state.filters.to);
  const { expenses, pagination } = await api(
    `/api/groups/${state.groupId}/expenses?${params}`,
  );
  state.pagination = pagination;
  const rows = expenses.map((e) =>
    el("tr", {},
      el("td", {}, e.spent_at.slice(0, 10)),
      el("td", {}, e.description),
      el("td", {}, el("span", { class: "tag" }, e.category)),
      el("td", {}, memberName(e.paid_by)),
      el("td", { class: "num" }, e.amount_display)),
  );
  if (!rows.length) {
    rows.push(el("tr", {}, el("td", { colspan: "5", class: "muted" }, "No expenses here yet.")));
  }
  $("expense-rows").replaceChildren(...rows);
  $("page-info").textContent =
    `Page ${pagination.page} of ${pagination.pages} · ${pagination.total} expenses`;
  $("prev-page").disabled = !pagination.has_prev;
  $("next-page").disabled = !pagination.has_next;
}

async function loadActivity() {
  const { activity } = await api(`/api/groups/${state.groupId}/activity`);
  $("activity").replaceChildren(
    ...activity.map((a) =>
      el("li", {}, el("span", {}, a.message), el("time", { class: "muted" }, a.created_at.slice(0, 16).replace("T", " ")))),
  );
}

// -- form ------------------------------------------------------------------

function renderForm() {
  const members = state.group.members;
  $("paid-by").replaceChildren(...members.map((m) => el("option", { value: m.id }, m.name)));
  $("category").replaceChildren(...state.meta.categories.map((c) => el("option", { value: c }, c)));
  $("split-members").replaceChildren(
    ...members.map((m) => {
      const box = el("input", { type: "checkbox", name: "split", value: m.id });
      box.checked = true;
      return el("label", { class: "chip" }, box, m.name);
    }),
  );
  const form = $("expense-form");
  form.spent_at.value = new Date().toISOString().slice(0, 10);
}

async function submitExpense(event) {
  event.preventDefault();
  const form = event.target;
  const error = $("form-error");
  error.hidden = true;
  const members = [...form.querySelectorAll("input[name=split]:checked")].map((b) => Number(b.value));
  try {
    await api(`/api/groups/${state.groupId}/expenses`, {
      method: "POST",
      body: JSON.stringify({
        description: form.description.value,
        amount: form.amount.value,
        paid_by: Number(form.paid_by.value),
        category: form.category.value,
        spent_at: form.spent_at.value || undefined,
        split: { method: "equal", members },
      }),
    });
    form.description.value = "";
    form.amount.value = "";
    state.page = 1;
    await loadGroup();
  } catch (err) {
    error.textContent = err.message;
    error.hidden = false;
  }
}

// -- wiring ----------------------------------------------------------------

async function start() {
  state.meta = await api("/api/meta");
  $("group-select").addEventListener("change", async (e) => {
    state.groupId = Number(e.target.value);
    state.page = 1;
    history.replaceState(null, "", `?group=${state.groupId}`);
    await loadGroup();
  });
  $("expense-form").addEventListener("submit", submitExpense);
  $("filter-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    state.filters = { from: e.target.from.value, to: e.target.to.value };
    state.page = 1;
    await loadExpenses();
  });
  $("prev-page").addEventListener("click", async () => {
    if (state.pagination && state.pagination.has_prev) {
      state.page -= 1;
      await loadExpenses();
    }
  });
  $("next-page").addEventListener("click", async () => {
    if (state.pagination && state.pagination.has_next) {
      state.page += 1;
      await loadExpenses();
    }
  });
  await loadGroups();
}

start().catch((err) => {
  $("group-name").textContent = "Something went wrong";
  $("group-meta").textContent = err.message;
});
