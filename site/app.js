const PAPERS = ["pink", "yellow", "green", "blue", "orange", "lilac", "teal", "kraft", "coral"];

const form = document.querySelector("#filters");
const searchInput = document.querySelector("#search");
const genreSelect = document.querySelector("#genre");
const minPriceInput = document.querySelector("#min-price");
const maxPriceInput = document.querySelector("#max-price");
const statusText = document.querySelector("#status");
const actionButton = document.querySelector("#action");
const bookList = document.querySelector("#books");

const currency = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

let books = [];
let genres = [];

// "Memórias" and "memorias" must match, so accents and case are ignored
function normalize(text) {
  return text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
}

// textContent never runs HTML, so a title with tags is shown as plain text
function createElement(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text) element.textContent = text;
  return element;
}

// Colored cover, used when the book has no photo or the photo fails to load
function createPaperCover(book) {
  const cover = createElement("article", "cover");
  const paper = PAPERS[genres.indexOf(book.genre) % PAPERS.length];
  cover.style.setProperty("--paper", `var(--${paper})`);
  cover.append(
    createElement("p", "", book.author),
    createElement("h2", "", book.title),
    createElement("p", "", book.genre),
  );
  return cover;
}

function createCover(book) {
  const coverId = COVERS[book.title];
  if (!coverId) return createPaperCover(book);

  const image = createElement("img", "photo");
  image.alt = `${book.title}, de ${book.author}`;
  image.loading = "lazy";
  image.onerror = () => image.replaceWith(createPaperCover(book));
  image.src = `https://covers.openlibrary.org/b/id/${coverId}-L.jpg`;
  return image;
}

// E10: the number is shown only when few copies are left
const FEW_COPIES = 3;

function stockText(book) {
  if (!book.available) return "Esgotado";
  if (book.stock <= FEW_COPIES) return book.stock === 1 ? "Resta 1 unidade" : `Restam ${book.stock} unidades`;
  return "";
}

function createBookItem(book) {
  const item = createElement("li");
  const button = createElement("button", "book-button");
  button.type = "button";
  const stock = stockText(book);
  button.setAttribute(
    "aria-label",
    `${book.title}, de ${book.author}, ${currency.format(book.price)}${stock ? `, ${stock.toLowerCase()}` : ""}`,
  );

  // E7: a sold-out book keeps its cover, with a label on top
  const cover = createElement("div", book.available ? "cover-wrap" : "cover-wrap sold-out");
  cover.append(createCover(book));
  if (!book.available) cover.append(createElement("span", "sold-out-label", "Esgotado"));

  button.append(cover, createElement("p", "price", currency.format(book.price)));
  if (book.available && stock) button.append(createElement("p", "stock-left", stock));
  button.onclick = () => openBook(book);
  item.append(button);
  return item;
}

function filterBooks() {
  const search = normalize(searchInput.value.trim());
  const genre = genreSelect.value;
  const { min, max } = priceRange();

  return books.filter((book) =>
    normalize(`${book.title} ${book.author}`).includes(search)
    && (!genre || book.genre === genre)
    && book.price >= min
    && book.price <= max
  );
}

// An empty field means "no limit"
function priceRange() {
  const min = minPriceInput.value === "" ? 0 : Number(minPriceInput.value);
  const max = maxPriceInput.value === "" ? Infinity : Number(maxPriceInput.value);
  return { min, max };
}

function clearFilters() {
  form.reset();
  render();
  searchInput.focus();
}

function showAction(label, onClick) {
  actionButton.textContent = label;
  actionButton.onclick = onClick;
  actionButton.hidden = false;
}

function render() {
  const found = filterBooks();
  bookList.replaceChildren(...found.map(createBookItem));
  actionButton.hidden = true;

  const { min, max } = priceRange();

  if (books.length === 0) {
    statusText.textContent = "O catálogo ainda está vazio.";
  } else if (min > max) {
    statusText.textContent = "O preço mínimo não pode ser maior que o máximo.";
    showAction("Limpar filtros", clearFilters);
  } else if (found.length === 0) {
    statusText.textContent = "Nenhum livro com esses filtros.";
    showAction("Limpar filtros", clearFilters);
  } else {
    statusText.textContent = found.length === 1 ? "1 livro" : `${found.length} livros`;
  }
}

async function loadBooks() {
  statusText.textContent = "Carregando os livros...";
  actionButton.hidden = true;

  try {
    const response = await fetch("/books");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    books = await response.json();
  } catch (error) {
    console.error(error);
    statusText.textContent = "Não foi possível carregar os livros.";
    showAction("Tentar de novo", loadBooks);
    return;
  }

  books.sort((a, b) => a.title.localeCompare(b.title, "pt-BR"));
  genres = [...new Set(books.map((book) => book.genre))].sort((a, b) => a.localeCompare(b, "pt-BR"));
  genreSelect.replaceChildren(new Option("Todos", ""), ...genres.map((genre) => new Option(genre, genre)));
  render();
}

form.addEventListener("input", render);
form.addEventListener("submit", (event) => event.preventDefault());
loadBooks();
