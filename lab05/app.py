import base64
import hashlib
from cryptography.fernet import Fernet, InvalidToken


def generate_key(name: str, birth_date: str, secret_word: str) -> bytes:
    # формуємо рядок з персональних даних і хешуємо
    raw_data = f"{name.replace(' ', '')}{birth_date}{secret_word}".encode("utf-8")
    hashed = hashlib.sha256(raw_data).digest()
    return base64.urlsafe_b64encode(hashed)


def encrypt_message(message: str, key: bytes) -> str:
    # симетричне шифрування тексту
    cipher = Fernet(key)
    encrypted_bytes = cipher.encrypt(message.encode("utf-8"))
    return encrypted_bytes.decode("utf-8")


def decrypt_message(token: str, key: bytes) -> str:
    cipher = Fernet(key)
    try:
        decrypted_bytes = cipher.decrypt(token.encode("utf-8"))
        return decrypted_bytes.decode("utf-8")
    except InvalidToken:
        # якщо ключ не підходить або текст змінили
        return "помилка розшифрування: невірний ключ або пошкоджені дані"


def demo_exchange():
    print("=== ДЕМОНСТРАЦІЯ ЗАХИЩЕНОГО ОБМІНУ ===")
    sender = "mariia.puhachova@hneu.net"
    receiver = "alexey.koval@gmail.com"

    # спільні параметри для генерації симетричного ключа
    key = generate_key("PuhachovaMariia", "31012004", "Lab5Secret")
    print(f"Відправник: {sender}")
    print(f"Отримувач: {receiver}")
    print(f"Згенерований ключ: {key.decode('utf-8')}\n")

    message = "привіт! зустрічаємося завтра о 15:00, не забудь каву."
    encrypted = encrypt_message(message, key)
    print(f"Оригінал: {message}")
    print(f"Зашифроване повідомлення:\n{encrypted}\n")

    decrypted = decrypt_message(encrypted, key)
    print(f"Розшифровано отримувачем: {decrypted}")

    # перевірка з неправильним ключем
    wrong_key = generate_key("OtherUser", "01012000", "Wrong")
    print(f"Спроба з чужим ключем: {decrypt_message(encrypted, wrong_key)}\n")


def main():
    while True:
        print("--- Email-шифратор ---")
        print("1. Зашифрувати повідомлення")
        print("2. Розшифрувати повідомлення")
        print("3. Демонстрація обміну")
        print("0. Вихід")

        choice = input("Обери дію: ").strip()

        if choice == "0":
            break
        elif choice == "3":
            demo_exchange()
        elif choice in ("1", "2"):
            name = input("Ім'я та прізвище (напр. PuhachovaMariia): ").strip()
            birth = input("Дата народження (напр. 31012004): ").strip()
            secret = input("Спільне секретне слово: ").strip()
            key = generate_key(name, birth, secret)

            if choice == "1":
                text = input("Введи текст повідомлення: ")
                result = encrypt_message(text, key)
                print(f"\nКлюч: {key.decode('utf-8')}")
                print(f"Зашифровані дані:\n{result}\n")
            else:
                token = input("Встав зашифроване повідомлення: ").strip()
                result = decrypt_message(token, key)
                print(f"\nРезультат: {result}\n")
        else:
            print("Невірний вибір, спробуй ще раз.\n")


if __name__ == "__main__":
    main()
