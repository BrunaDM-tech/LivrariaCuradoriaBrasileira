// Admin area: shown at /#admin. Uses createElement, currency and loadBooks from app.js.
// The admin key stays in sessionStorage, so it is forgotten when the tab is closed.

const KEY_STORAGE = "adminKey";

const storeView = document.querySelector("#store");
const adminView = document.querySelector("#admin");
const topActions = document.querySelector("#top-actions");
const loginSection = document.querySelector("#admin-login");
const loginForm = document.querySelector("#login-form");
const keyInput = document.querySelector("#admin-key");
const loginError = document.querySelector("#login-error");
const panel = document.querySelector("#admin-panel");
const notice = document.querySelector("#admin-notice");
const tabButtons = document.querySelectorAll("[data-tab]");

const bookForm = document.querySelector("#book-form");
const bookFormTitle = document.querySelector("#book-form-title");
const bookError = document.querySelector("#book-error");
const bookConfirm = document.querySelector("#book-confirm");
const cancelEditButton = document.querySelector("#cancel-edit");
const fields = {
  title: document.querySelector("#book-title"),
  author: document.querySelector("#book-author"),
  genre: document.querySelector("#book-genre"),
  price: document.querySelector("#book-price"),
  stock: document.querySelector("#book-stock"),
};
const stockField = document.querySelector("#book-stock-field");

let editingId = null;
let pendingBook = null;

class AuthError extends Error {}

// fetch with the admin key; a 401 sends the admin back to the login screen
async function adminFetch(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": sessionStorage.getItem(KEY_STORAGE) || "",
      ...options.headers,
    },
  });
  if (response.status === 401) {
    logout("A chave de admin está errada ou expirou. Entre de novo.");
    throw new AuthError();
  }
  return response;
}

async function errorMessage(response) {
  try {
    const body = await response.json();
    if (typeof body.detail === "string") return body.detail;
  } catch {
    // Not JSON: fall through to the generic message
  }
  return `Erro ${response.status}. Tente de novo.`;
}

function showNotice(text) {
  notice.textContent = text;
  notice.hidden = !text;
}

/* ---------- Showing the store or the admin area ---------- */

function route() {
  const inAdmin = location.hash === "#admin";
  storeView.hidden = inAdmin;
  adminView.hidden = !inAdmin;
  topActions.hidden = inAdmin;
  if (!inAdmin) return;

  if (sessionStorage.getItem(KEY_STORAGE)) {
    openPanel();
  } else {
    loginSection.hidden = false;
    panel.hidden = true;
    keyInput.focus();
  }
}

/* ---------- Login ---------- */

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  loginError.hidden = true;

  // The forecast is an admin route, so it tells us whether the key is right
  const response = await fetch("/reports/sales-forecast", {
    headers: { "X-API-Key": keyInput.value },
  });

  if (response.ok) {
    sessionStorage.setItem(KEY_STORAGE, keyInput.value);
    loginForm.reset();
    openPanel();
    return;
  }

  loginError.textContent = response.status === 401
    ? "Chave incorreta."
    : await errorMessage(response);
  loginError.hidden = false;
});

function logout(message = "") {
  sessionStorage.removeItem(KEY_STORAGE);
  panel.hidden = true;
  loginSection.hidden = false;
  loginError.textContent = message;
  loginError.hidden = !message;
}

document.querySelector("#logout").addEventListener("click", () => logout());

function openPanel() {
  loginSection.hidden = true;
  panel.hidden = false;
  showTab("catalog");
}

/* ---------- Tabs ---------- */

const TAB_LOADERS = {
  catalog: loadCatalog,
  stock: loadStock,
  "new-book": () => fields.title.focus(),
  forecast: loadForecast,
  "best-sellers": loadBestSellers,
  order: () => document.querySelector("#order-id").focus(),
};

function showTab(name) {
  for (const button of tabButtons) {
    const selected = button.dataset.tab === name;
    button.setAttribute("aria-selected", String(selected));
    document.querySelector(`#tab-${button.dataset.tab}`).hidden = !selected;
  }
  showNotice("");
  Promise.resolve(TAB_LOADERS[name]()).catch((error) => {
    if (error instanceof AuthError) return;
    console.error(error);
    showNotice("Não foi possível carregar. Tente de novo.");
  });
}

for (const button of tabButtons) {
  button.addEventListener("click", () => showTab(button.dataset.tab));
}

/* ---------- Catalog: list, edit, remove ---------- */

async function loadCatalog() {
  const rows = document.querySelector("#catalog-rows");
  const response = await fetch("/books");
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const catalog = await response.json();

  document.querySelector("#catalog-count").textContent =
    catalog.length === 1 ? "1 livro no catálogo" : `${catalog.length} livros no catálogo`;

  const genres = [...new Set(catalog.map((book) => book.genre))].sort((a, b) => a.localeCompare(b, "pt-BR"));
  document.querySelector("#genre-options").replaceChildren(...genres.map((genre) => new Option(genre)));

  rows.replaceChildren(...catalog.map((book) => {
    const row = createElement("tr");
    const actions = createElement("td", "row-actions");
    const edit = createElement("button", "link-button", "Editar");
    const remove = createElement("button", "link-button danger", "Remover");
    edit.type = "button";
    remove.type = "button";
    edit.onclick = () => startEdit(book);
    remove.onclick = () => removeBook(book);
    actions.append(edit, remove);
    row.append(
      createElement("td", "num", String(book.id)),
      createElement("td", "", book.title),
      createElement("td", "", book.author),
      createElement("td", "", book.genre),
      createElement("td", "num", currency.format(book.price)),
      actions,
    );
    return row;
  }));
}

async function removeBook(book) {
  if (!confirm(`Remover "${book.title}" do catálogo?`)) return;

  try {
    const response = await adminFetch(`/books/${book.id}`, { method: "DELETE" });
    if (!response.ok) {
      showNotice(await errorMessage(response));
      return;
    }
    await loadCatalog();
    showNotice(`"${book.title}" foi removido.`);
    loadBooks();
  } catch (error) {
    if (!(error instanceof AuthError)) showNotice("Não foi possível remover. Tente de novo.");
  }
}

/* ---------- Stock: see and restock (E8, E9) ---------- */

async function loadStock() {
  const rows = document.querySelector("#stock-rows");
  const response = await fetch("/books");
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const catalog = await response.json();
  // Sold-out books first, then the ones with fewer copies
  catalog.sort((a, b) => a.stock - b.stock || a.title.localeCompare(b.title, "pt-BR"));

  rows.replaceChildren(...catalog.map((book) => {
    const row = createElement("tr");
    const form = createElement("form", "restock-form");
    const amount = createElement("input");
    const submit = createElement("button", "link-button", "Repor");
    amount.type = "number";
    amount.min = "1";
    amount.step = "1";
    amount.required = true;
    amount.inputMode = "numeric";
    amount.setAttribute("aria-label", `Exemplares a repor de ${book.title}`);
    submit.type = "submit";
    form.append(amount, submit);
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      restock(book, Number(amount.value));
    });

    const quantity = createElement("td", "num", book.available ? String(book.stock) : "0 · esgotado");
    if (!book.available) quantity.classList.add("error");
    const cell = createElement("td");
    cell.append(form);
    row.append(createElement("td", "", book.title), createElement("td", "", book.author), quantity, cell);
    return row;
  }));
}

async function restock(book, amount) {
  if (!Number.isInteger(amount) || amount <= 0) {
    showNotice("A reposição precisa ser um número inteiro maior que 0.");
    return;
  }
  try {
    const response = await adminFetch(`/stock/${book.id}/restock`, {
      method: "POST",
      body: JSON.stringify({ quantity: amount }),
    });
    if (!response.ok) {
      showNotice(await errorMessage(response));
      return;
    }
    const stock = await response.json();
    await loadStock();
    showNotice(`"${book.title}" agora tem ${stock.quantity} ${stock.quantity === 1 ? "exemplar" : "exemplares"}.`);
    loadBooks();
  } catch (error) {
    if (!(error instanceof AuthError)) showNotice("Não foi possível repor. Tente de novo.");
  }
}

/* ---------- New book / edit book, with a confirmation step ---------- */

function startEdit(book) {
  editingId = book.id;
  fields.title.value = book.title;
  fields.author.value = book.author;
  fields.genre.value = book.genre;
  fields.price.value = book.price;
  showTab("new-book");
  bookFormTitle.textContent = `Editar livro #${book.id}`;
  cancelEditButton.hidden = false;
  // The stock changes in the Estoque tab, never by editing the book
  stockField.hidden = true;
}

function resetBookForm() {
  editingId = null;
  pendingBook = null;
  bookForm.reset();
  bookFormTitle.textContent = "Cadastrar livro";
  cancelEditButton.hidden = true;
  stockField.hidden = false;
  bookError.hidden = true;
  bookConfirm.hidden = true;
  bookForm.hidden = false;
}

cancelEditButton.addEventListener("click", resetBookForm);

bookForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const book = {
    title: fields.title.value.trim(),
    author: fields.author.value.trim(),
    genre: fields.genre.value.trim(),
    price: Number(fields.price.value),
  };
  const creating = editingId === null;
  // E2: an empty field means 0 copies
  if (creating) book.stock = fields.stock.value === "" ? 0 : Number(fields.stock.value);

  if (!book.title || !book.author || !book.genre || !(book.price > 0)) {
    bookError.textContent = "Preencha todos os campos e use um preço maior que zero.";
    bookError.hidden = false;
    return;
  }
  if (creating && !(Number.isInteger(book.stock) && book.stock >= 0)) {
    bookError.textContent = "O estoque inicial precisa ser um número inteiro, 0 ou mais.";
    bookError.hidden = false;
    return;
  }

  bookError.hidden = true;
  pendingBook = book;
  const summary = document.querySelector("#book-summary");
  summary.replaceChildren(
    createElement("dt", "", "Título"), createElement("dd", "", book.title),
    createElement("dt", "", "Autor"), createElement("dd", "", book.author),
    createElement("dt", "", "Gênero"), createElement("dd", "", book.genre),
    createElement("dt", "", "Preço"), createElement("dd", "", currency.format(book.price)),
  );
  if (creating) {
    summary.append(createElement("dt", "", "Estoque inicial"), createElement("dd", "", String(book.stock)));
  }
  bookForm.hidden = true;
  bookConfirm.hidden = false;
});

document.querySelector("#confirm-fix").addEventListener("click", () => {
  bookConfirm.hidden = true;
  bookForm.hidden = false;
  fields.title.focus();
});

document.querySelector("#confirm-cancel").addEventListener("click", () => {
  resetBookForm();
  showNotice("Cadastro cancelado.");
});

document.querySelector("#confirm-save").addEventListener("click", async () => {
  const editing = editingId !== null;
  try {
    const response = await adminFetch(editing ? `/books/${editingId}` : "/books", {
      method: editing ? "PUT" : "POST",
      body: JSON.stringify(pendingBook),
    });
    if (!response.ok) {
      showNotice(await errorMessage(response));
      return;
    }
    const saved = await response.json();
    resetBookForm();
    showNotice(editing ? `"${saved.title}" foi atualizado.` : `"${saved.title}" foi adicionado ao catálogo (id ${saved.id}).`);
    loadBooks();
  } catch (error) {
    if (!(error instanceof AuthError)) showNotice("Não foi possível salvar. Tente de novo.");
  }
});

/* ---------- Sales forecast ---------- */

async function loadForecast() {
  const list = document.querySelector("#forecast-bars");
  const response = await adminFetch("/reports/sales-forecast");
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const forecast = await response.json();
  const highest = Math.max(1, ...forecast.map((book) => book.predicted_sales));

  if (forecast.length === 0) {
    list.replaceChildren(createElement("li", "hint", "O catálogo está vazio."));
    return;
  }

  list.replaceChildren(...forecast.map((book) => {
    const item = createElement("li");
    const track = createElement("div", "bar-track");
    const bar = createElement("div", "bar");
    bar.style.width = `${(book.predicted_sales / highest) * 100}%`;
    track.append(bar);
    item.append(
      createElement("span", "bar-label", book.title),
      track,
      createElement("span", "bar-value", `${book.predicted_sales} un.`),
    );
    item.title = `Últimos 6 meses (simulado): ${book.history.join(", ")}`;
    return item;
  }));
}

/* ---------- Best sellers ---------- */

async function loadBestSellers() {
  const rows = document.querySelector("#best-seller-rows");
  const response = await adminFetch("/reports/best-sellers?limit=50");
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const ranking = await response.json();

  if (ranking.length === 0) {
    const row = createElement("tr");
    const cell = createElement("td", "hint", "Nenhum pedido ainda. O ranking aparece depois da primeira venda.");
    cell.colSpan = 5;
    row.append(cell);
    rows.replaceChildren(row);
    return;
  }

  rows.replaceChildren(...ranking.map((book, index) => {
    const row = createElement("tr");
    row.append(
      createElement("td", "num", String(index + 1)),
      createElement("td", "", book.title),
      createElement("td", "", book.author),
      createElement("td", "num", String(book.quantity_sold)),
      createElement("td", "num", currency.format(book.total_sold)),
    );
    return row;
  }));
}

/* ---------- Order lookup ---------- */

document.querySelector("#order-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const result = document.querySelector("#order-result");
  const orderId = document.querySelector("#order-id").value;
  let response;
  try {
    response = await adminFetch(`/orders/${orderId}`);
  } catch (error) {
    if (!(error instanceof AuthError)) {
      result.replaceChildren(createElement("p", "error", "Não foi possível buscar o pedido. Tente de novo."));
    }
    return;
  }

  if (response.status === 404) {
    result.replaceChildren(createElement("p", "error", `Pedido ${orderId} não encontrado.`));
    return;
  }
  if (!response.ok) {
    result.replaceChildren(createElement("p", "error", await errorMessage(response)));
    return;
  }

  const order = await response.json();
  const [year, month, day] = order.date.split("-");
  const card = createElement("article", "order-card");
  const items = createElement("ul");
  items.append(...order.items.map((item) =>
    createElement("li", "", `${item.quantity}× ${item.title} — ${currency.format(item.unit_price)}`)
  ));
  card.append(
    createElement("h3", "", `Pedido #${order.id}`),
    createElement("p", "hint", `${day}/${month}/${year} · ${order.customer_name}`),
    items,
    createElement("p", "price", `Total: ${currency.format(order.total)}`),
  );
  result.replaceChildren(card);
});

window.addEventListener("hashchange", route);
route();
