// Customer area: book details with the synopsis, cart and checkout.
// Uses createElement, createCover and currency from app.js.
// The cart is kept in localStorage, so it survives a page reload.

const CART_STORAGE = "cart";

const bookDialog = document.querySelector("#book-dialog");
const cartDialog = document.querySelector("#cart-dialog");
const cartCount = document.querySelector("#cart-count");
const cartView = document.querySelector("#cart-view");
const checkoutForm = document.querySelector("#checkout-form");
const orderDone = document.querySelector("#order-done");
const checkoutError = document.querySelector("#checkout-error");

// Synopses already fetched, so reopening a book does not call the API again
const synopses = new Map();
let currentBook = null;

/* ---------- Cart storage ---------- */

function readCart() {
  try {
    return JSON.parse(localStorage.getItem(CART_STORAGE)) || [];
  } catch {
    return [];
  }
}

function saveCart(cart) {
  localStorage.setItem(CART_STORAGE, JSON.stringify(cart));
  updateCartCount();
}

function cartTotal(cart) {
  return cart.reduce((total, item) => total + item.price * item.quantity, 0);
}

function updateCartCount() {
  cartCount.textContent = readCart().reduce((count, item) => count + item.quantity, 0);
}

// The stock is saved with the item so the cart can stop at it. The server
// checks again at checkout (C11), because the stock may change meanwhile.
function addToCart(book) {
  const cart = readCart();
  const item = cart.find((entry) => entry.id === book.id);
  if (item) {
    item.stock = book.stock;
    if (item.quantity >= book.stock) return false;
    item.quantity += 1;
  } else {
    cart.push({ id: book.id, title: book.title, author: book.author, price: book.price, stock: book.stock, quantity: 1 });
  }
  saveCart(cart);
  return true;
}

function atStockLimit(item) {
  return item.stock !== undefined && item.quantity >= item.stock;
}

function changeQuantity(bookId, delta) {
  const cart = readCart()
    .map((item) => (item.id === bookId ? { ...item, quantity: item.quantity + delta } : item))
    .filter((item) => item.quantity > 0);
  saveCart(cart);
  renderCart();
}

/* ---------- Book details ---------- */

function openBook(book) {
  currentBook = book;
  document.querySelector("#book-dialog-cover").replaceChildren(createCover(book));
  document.querySelector("#book-dialog-title").textContent = book.title;
  document.querySelector("#book-dialog-meta").textContent = `${book.author} · ${book.genre}`;
  document.querySelector("#book-dialog-price").textContent = currency.format(book.price);

  // E7 and E10: sold out, or how many are left when few
  const stock = document.querySelector("#book-dialog-stock");
  stock.textContent = stockText(book);
  stock.hidden = !stock.textContent;
  stock.className = book.available ? "stock-left" : "error";
  const addButton = document.querySelector("#add-to-cart");
  addButton.disabled = !book.available;
  addButton.textContent = book.available ? "Adicionar ao carrinho" : "Esgotado";

  document.querySelector("#book-dialog-actions").hidden = false;
  document.querySelector("#book-dialog-added").hidden = true;
  bookDialog.showModal();
  loadSynopsis(book);
}

async function loadSynopsis(book) {
  const text = document.querySelector("#book-dialog-synopsis");

  if (synopses.has(book.id)) {
    text.textContent = synopses.get(book.id);
    return;
  }

  text.textContent = "Carregando sinopse...";
  let synopsis = "Sinopse indisponível no momento.";
  try {
    const response = await fetch(`/books/${book.id}/synopsis`);
    if (response.ok) {
      synopsis = (await response.json()).synopsis;
      synopses.set(book.id, synopsis);
    }
  } catch (error) {
    console.error(error);
  }

  // The customer may have opened another book while this one loaded
  if (currentBook === book) text.textContent = synopsis;
}

document.querySelector("#add-to-cart").addEventListener("click", () => {
  const added = addToCart(currentBook);
  document.querySelector("#book-dialog-added-text").textContent = added
    ? `"${currentBook.title}" adicionado ao carrinho!`
    : `Você já tem no carrinho todos os exemplares de "${currentBook.title}" que temos.`;
  document.querySelector("#book-dialog-actions").hidden = true;
  document.querySelector("#book-dialog-added").hidden = false;
  document.querySelector("#go-to-cart").focus();
});

document.querySelector("#go-to-cart").addEventListener("click", () => {
  bookDialog.close();
  openCart();
});

/* ---------- Cart ---------- */

function showCartStep(step) {
  cartView.hidden = step !== "cart";
  checkoutForm.hidden = step !== "checkout";
  orderDone.hidden = step !== "done";
}

function renderCart() {
  const cart = readCart();
  const empty = cart.length === 0;

  document.querySelector("#cart-empty").hidden = !empty;
  document.querySelector("#cart-actions").querySelector("#start-checkout").hidden = empty;
  document.querySelector("#cart-total").textContent = empty ? "" : `Total: ${currency.format(cartTotal(cart))}`;

  document.querySelector("#cart-items").replaceChildren(...cart.map((item) => {
    const row = createElement("li");
    const info = createElement("div");
    info.append(
      createElement("p", "cart-title", item.title),
      createElement("p", "hint", `${item.author} · ${currency.format(item.price)}`),
    );

    const quantity = createElement("div", "quantity");
    const minus = createElement("button", "", "−");
    const plus = createElement("button", "", "+");
    minus.type = "button";
    plus.type = "button";
    minus.setAttribute("aria-label", item.quantity === 1 ? `Remover ${item.title}` : `Diminuir ${item.title}`);
    plus.setAttribute("aria-label", `Aumentar ${item.title}`);
    plus.disabled = atStockLimit(item);
    if (plus.disabled) plus.title = "Não há mais exemplares em estoque";
    minus.onclick = () => changeQuantity(item.id, -1);
    plus.onclick = () => changeQuantity(item.id, 1);
    quantity.append(minus, createElement("span", "", String(item.quantity)), plus);

    row.append(info, quantity, createElement("p", "price", currency.format(item.price * item.quantity)));
    return row;
  }));
}

function openCart() {
  renderCart();
  showCartStep("cart");
  if (!cartDialog.open) cartDialog.showModal();
}

document.querySelector("#cart-link").addEventListener("click", openCart);

/* ---------- Checkout ---------- */

document.querySelector("#start-checkout").addEventListener("click", () => {
  document.querySelector("#checkout-total").textContent = currency.format(cartTotal(readCart()));
  checkoutError.hidden = true;
  showCartStep("checkout");
  document.querySelector("#customer-name").focus();
});

document.querySelector("#back-to-cart").addEventListener("click", () => showCartStep("cart"));

/* ---------- Idempotency key (checkout rules C15 to C18) ---------- */

// If the order reached the server but the answer was lost, the customer
// tries again. Sending the same key makes the server return the order it
// already placed instead of placing a second one. The key is kept with the
// exact order it was made for: the same order reuses it (even after a page
// reload), and any change to the cart or the customer data gets a new key.
const ATTEMPT_STORAGE = "checkoutAttempt";

function idempotencyKeyFor(bodyText) {
  try {
    const attempt = JSON.parse(localStorage.getItem(ATTEMPT_STORAGE));
    if (attempt && attempt.body === bodyText) return attempt.key;
  } catch {
    // Nothing saved, or not JSON: make a new key below
  }
  const key = crypto.randomUUID();
  localStorage.setItem(ATTEMPT_STORAGE, JSON.stringify({ key, body: bodyText }));
  return key;
}

checkoutForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = document.querySelector("#confirm-order");
  const payment = new FormData(checkoutForm).get("payment");
  const body = {
    customer_name: document.querySelector("#customer-name").value.trim(),
    customer_email: document.querySelector("#customer-email").value.trim(),
    items: readCart().map((item) => ({ book_id: item.id, quantity: item.quantity })),
  };
  const bodyText = JSON.stringify(body);

  checkoutError.hidden = true;
  button.disabled = true;
  try {
    const response = await fetch("/orders", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Idempotency-Key": idempotencyKeyFor(bodyText) },
      body: bodyText,
    });

    if (!response.ok) {
      if (response.status === 409) {
        // C11: "Estoque insuficiente para <título>", from the server
        const { detail } = await response.json();
        checkoutError.textContent = `${detail}. Volte ao carrinho e diminua a quantidade ou remova o livro.`;
        loadBooks();
      } else {
        checkoutError.textContent = response.status === 404
          ? "Um dos livros do carrinho não está mais no catálogo. Remova-o e tente de novo."
          : "Confira o nome e o e-mail e tente de novo.";
      }
      checkoutError.hidden = false;
      return;
    }

    const order = await response.json();
    document.querySelector("#order-done-text").textContent =
      `Pagamento via ${payment} confirmado. Pedido nº ${order.id}, total de ${currency.format(order.total)}.`;
    saveCart([]);
    localStorage.removeItem(ATTEMPT_STORAGE); // the next order gets a new key
    checkoutForm.reset();
    showCartStep("done");
    loadBooks(); // the stock went down, so the "Esgotado" labels may change
  } catch (error) {
    // No answer: the order may or may not have been placed. Trying again
    // with the same key is safe either way.
    console.error(error);
    checkoutError.textContent =
      "Não foi possível confirmar a compra. Pode tentar de novo: se o pedido já tiver sido feito, ele não será repetido.";
    checkoutError.hidden = false;
  } finally {
    button.disabled = false;
  }
});

/* ---------- Closing the dialogs ---------- */

for (const dialog of [bookDialog, cartDialog]) {
  for (const button of dialog.querySelectorAll("[data-close]")) {
    button.addEventListener("click", () => dialog.close());
  }
  // A tap outside the box closes it too
  dialog.addEventListener("click", (event) => {
    const box = dialog.getBoundingClientRect();
    const outside = event.clientX < box.left || event.clientX > box.right
      || event.clientY < box.top || event.clientY > box.bottom;
    if (event.target === dialog && outside) dialog.close();
  });
}

updateCartCount();
