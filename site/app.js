const PAPERS = ["pink", "yellow", "green", "blue", "orange", "lilac", "teal", "kraft", "coral"];

const form = document.querySelector("#filters");
const searchInput = document.querySelector("#search");
const genreSelect = document.querySelector("#genre");
const maxPriceSelect = document.querySelector("#max-price");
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

function createBookItem(book) {
  const item = createElement("li");
  item.append(createCover(book), createElement("p", "price", currency.format(book.price)));
  return item;
}

function filterBooks() {
  const search = normalize(searchInput.value.trim());
  const genre = genreSelect.value;
  const maxPrice = Number(maxPriceSelect.value) || Infinity;

  return books.filter((book) =>
    normalize(`${book.title} ${book.author}`).includes(search)
    && (!genre || book.genre === genre)
    && book.price <= maxPrice
  );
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

  if (books.length === 0) {
    statusText.textContent = "O catálogo ainda está vazio.";
  } else if (found.length === 0) {
    statusText.textContent = "Nenhum livro com esses filtros.";
    showAction("Limpar filtros", () => {
      form.reset();
      render();
      searchInput.focus();
    });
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
