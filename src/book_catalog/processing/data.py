"""Вхідний набір structured data: каталог книг як list[dict]."""

# Кортеж (tuple) — незмінний опис полів запису книги.
BOOK_FIELDS: tuple[str, ...] = ("isbn", "title", "author", "year", "pages")

books: list[dict] = [
    {"isbn": "9789660315105", "title": "Кобзар", "author": "Тарас Шевченко", "year": 2019, "pages": 704},
    {"isbn": "9789660145726", "title": "Лісова пісня", "author": "Леся Українка", "year": 2021, "pages": 192},
    {"isbn": "9786175850237", "title": "Захар Беркут", "author": "Іван Франко", "year": 2018, "pages": 224},
    {"isbn": "9786171234567", "title": "Лис Микита", "author": "Іван Франко", "year": 2016, "pages": 176},
    {
        "isbn": "9789660394322",
        "title": "Тіні забутих предків",
        "author": "Михайло Коцюбинський",
        "year": 2020,
        "pages": 160,
    },
    {
        "isbn": "9786176790150",
        "title": "Intermezzo",
        "author": "Михайло Коцюбинський",
        "year": 2022,
        "pages": 96,
    },
    {
        "isbn": "9781492056355",
        "title": "Fluent Python",
        "author": "Luciano Ramalho",
        "year": 2022,
        "pages": 1012,
    },
    {
        "isbn": "9781593279288",
        "title": "Python Crash Course",
        "author": "Eric Matthes",
        "year": 2019,
        "pages": 544,
    },
    {
        "isbn": "9780134685991",
        "title": "Effective Java",
        "author": "Joshua Bloch",
        "year": 2018,
        "pages": 412,
    },
    {
        "isbn": "9781617296222",
        "title": "Grokking Algorithms",
        "author": "Aditya Bhargava",
        "year": 2016,
        "pages": 256,
    },
    {
        "isbn": "9781119524830",
        "title": "Python All-in-One",
        "author": "John Shovic",
        "year": 2021,
        "pages": 704,
    },
    {"isbn": "9789660365872", "title": "Енеїда", "author": "Іван Котляревський", "year": 2017, "pages": 288},
]
