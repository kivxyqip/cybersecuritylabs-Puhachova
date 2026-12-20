import sqlite3
from datetime import datetime

DB_NAME = "coffee_shop.db"
LOG_FILE = "security_log.txt"


def log_attack(mode: str, user_input: str):
    # записуємо підозрілі спроби в журнал безпеки
    time_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{time_now}] режим={mode} | ввід={user_input}\n")


def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS guests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            favorite_drink TEXT NOT NULL,
            debt INTEGER NOT NULL,
            secret_note TEXT NOT NULL
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM guests")
    if cursor.fetchone()[0] == 0:
        sample_guests = [
            ("Марія", "кава з молоком", 0, "завжди дає чайові, код від вайфаю: coffee2026"),
            ("Олексій", "американо", 120, "не наливати в борг до зарплати"),
            ("Дмитро", "матча лате", 45, "постійно просить безлактозне молоко"),
            ("Анна", "флет вайт", 0, "сестра власника, знижка 50 відсотків"),
            ("Ігор", "еспресо", 300, "у чорному списку через сварку з баристою")
        ]
        cursor.executemany(
            "INSERT INTO guests (name, favorite_drink, debt, secret_note) VALUES (?, ?, ?, ?)",
            sample_guests
        )
        conn.commit()

    conn.close()


def is_suspicious(text: str) -> bool:
    # проста перевірка на типові символи ін'єкцій для логу
    lower_text = text.lower()
    markers = ["'", "--", ";", " or ", "drop ", "union ", "select "]
    return any(m in lower_text for m in markers)


def print_results(rows):
    if not rows:
        print("Нічого не знайдено.\n")
        return

    print("\n--- Знайдені записи ---")
    for row in rows:
        print(f"ID: {row[0]} | Ім'я: {row[1]} | Напій: {row[2]} | Борг: {row[3]} грн")
        print(f"Секретна нотатка: {row[4]}")
        print("-" * 50)
    print()


def search_vulnerable(guest_name: str):
    if is_suspicious(guest_name):
        log_attack("вразливий", guest_name)

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # навмисно вразливе підставлення вводу прямо в запит
    query = f"SELECT * FROM guests WHERE name = '{guest_name}'"
    print(f"\n[SQL] Виконується запит: {query}")

    try:
        cursor.execute(query)
        rows = cursor.fetchall()
        print_results(rows)
    except sqlite3.Error as e:
        print(f"Помилка БД: {e}\n")
    finally:
        conn.close()


def search_secure(guest_name: str):
    if is_suspicious(guest_name):
        log_attack("захищений", guest_name)
        print("\n[ЖУРНАЛ] Підозрілу спробу зафіксовано у security_log.txt")

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # безпечний параметризований запит
    query = "SELECT * FROM guests WHERE name = ?"
    print(f"[SQL] Виконується шаблон: {query} | параметр: {guest_name}")

    cursor.execute(query, (guest_name,))
    rows = cursor.fetchall()
    conn.close()
    print_results(rows)


def main():
    init_db()

    while True:
        print("=== База гостей кав'ярні ===")
        print("1. Пошук гостя у вразливій версії")
        print("2. Пошук гостя у захищеній версії")
        print("3. Показати журнал підозрілих запитів")
        print("0. Вихід")

        choice = input("Обери дію: ").strip()

        if choice == "0":
            break
        elif choice == "1":
            name = input("Введи ім'я гостя: ")
            search_vulnerable(name)
        elif choice == "2":
            name = input("Введи ім'я гостя: ")
            search_secure(name)
        elif choice == "3":
            try:
                with open(LOG_FILE, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                print("\n--- Журнал безпеки ---")
                print(content if content else "Журнал поки порожній.")
                print()
            except FileNotFoundError:
                print("\nЖурнал ще не створено.\n")
        else:
            print("Невірний вибір, спробуй ще раз.\n")


if __name__ == "__main__":
    main()
