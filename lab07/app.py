import base64
import hashlib
import os
from cryptography.fernet import Fernet, InvalidToken
from PIL import Image

START_MARKER = b"<|START|>"
END_MARKER = b"<|END|>"

DEFAULT_IMG = "original.png"
DEFAULT_STEGO = "puhachova_stego.png"
DEFAULT_SECRET = "secret_doc.txt"
DEFAULT_RESTORED = "restored_doc.txt"
DEFAULT_JPG = "puhachova_compressed.jpg"


def derive_key(password: str) -> bytes:
    # генерація 32-байтного ключа через sha-256
    digest = hashlib.sha256(password.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def hide_message(image_path: str, secret_data: str, output_path: str) -> None:
    image = Image.open(image_path).convert("RGB")
    pixels = list(image.get_flattened_data())

    # формування блоку з маркерами та заголовком довжини
    data_bytes = secret_data.encode("utf-8")
    full_message = START_MARKER + data_bytes + END_MARKER
    binary_message = format(len(full_message), "032b") + "".join(
        format(byte, "08b") for byte in full_message
    )

    capacity_bits = len(pixels) * 3
    if len(binary_message) > capacity_bits:
        raise ValueError("повідомлення завелике для цього зображення")

    used_bits = len(binary_message)
    usage_percent = used_bits / capacity_bits * 100

    # запис бітів у молодші біти rgb-каналів
    new_pixels = []
    bit_index = 0
    for pixel in pixels:
        new_pixel = []
        for channel in pixel:
            if bit_index < used_bits:
                channel = (channel & 254) | int(binary_message[bit_index])
                bit_index += 1
            new_pixel.append(channel)
        new_pixels.append(tuple(new_pixel))

    stego_image = Image.new("RGB", image.size)
    stego_image.putdata(new_pixels)
    stego_image.save(output_path, format="PNG")

    print("\n" + "=" * 42)
    print("       ЗВІТ ПРО ПРИХОВУВАННЯ")
    print("=" * 42)
    print(f"Розмір зображення: {image.width} x {image.height}")
    print(f"Розмір шифротексту: {len(data_bytes)} байтів")
    print(f"Доступна місткість: {capacity_bits} бітів")
    print(f"Використано: {used_bits} бітів ({usage_percent:.4f}%)")
    print(f"Стегоконтейнер збережено: {output_path}")
    print("=" * 42)


def extract_message(image_path: str) -> str:
    image = Image.open(image_path).convert("RGB")
    pixels = list(image.get_flattened_data())

    bits = "".join(str(channel & 1) for pixel in pixels for channel in pixel)
    if len(bits) < 32:
        raise ValueError("недостатньо даних для читання")

    message_length = int(bits[:32], 2)
    available_bytes = (len(bits) - 32) // 8
    if message_length <= 0 or message_length > available_bytes:
        raise ValueError("некоректна довжина або зображення не містить даних")

    message_bits = bits[32:32 + message_length * 8]
    message_bytes = bytes(
        int(message_bits[i:i + 8], 2) for i in range(0, len(message_bits), 8)
    )

    if not message_bytes.startswith(START_MARKER):
        raise ValueError("маркер початку не знайдено")
    if not message_bytes.endswith(END_MARKER):
        raise ValueError("маркер кінця не знайдено, дані пошкоджено")

    return message_bytes[len(START_MARKER):-len(END_MARKER)].decode("utf-8")


def ask_path(prompt: str, default: str) -> str:
    val = input(f"{prompt} (Enter — {default}): ").strip().strip('"')
    return val if val else default


def main():
    last_stego_path = DEFAULT_STEGO

    while True:
        print("\n" + "=" * 44)
        print("   СИСТЕМА ДВОЕТАПНОГО ЗАХИСТУ (ЛР №7)")
        print("=" * 44)
        print("1. Захистити файл (Fernet + LSB у PNG)")
        print("2. Відновити файл (розшифрування з PNG)")
        print("3. Тест: спроба обходу з неправильним ключем")
        print("4. Тест: атака модифікації (зміна 1 символу)")
        print("5. Тест: стійкість до перестиснення в JPEG")
        print("0. Вихід")
        print("=" * 44)

        choice = input("Оберіть дію (0-5): ").strip()

        if choice == "1":
            print("\n--- Захист файлу ---")
            secret_path = ask_path("Шлях до текстового файлу", DEFAULT_SECRET)
            image_path = ask_path("Шлях до вихідного PNG", DEFAULT_IMG)
            output_path = ask_path("Назва стегоконтейнера PNG", DEFAULT_STEGO)
            if not output_path.lower().endswith(".png"):
                output_path += ".png"

            password = input("Введіть пароль для ключа Fernet: ").strip()
            if not password:
                print("Помилка: пароль не може бути порожнім.")
                continue

            try:
                with open(secret_path, "r", encoding="utf-8") as f:
                    secret_text = f.read()

                fernet = Fernet(derive_key(password))
                encrypted_token = fernet.encrypt(secret_text.encode("utf-8")).decode("utf-8")
                print(f"\n[Етап 1] Зашифровано (Fernet): {encrypted_token[:45]}...")

                hide_message(image_path, encrypted_token, output_path)
                last_stego_path = output_path
            except (OSError, ValueError, UnicodeError) as error:
                print(f"\nПомилка: {error}")

        elif choice == "2":
            print("\n--- Відновлення файлу ---")
            stego_path = ask_path("Шлях до стегоконтейнера", last_stego_path)
            password = input("Введіть пароль для розшифрування: ").strip()

            try:
                extracted = extract_message(stego_path)
                fernet = Fernet(derive_key(password))
                decrypted = fernet.decrypt(extracted.encode("utf-8")).decode("utf-8")

                print("\n--- Відновлений вміст ---")
                print(decrypted)
                print("-" * 25)

                save_choice = input("Зберегти у TXT-файл? (т/н): ").strip().lower()
                if save_choice in ("т", "так", "y", "yes"):
                    out_txt = ask_path("Назва TXT-файлу", DEFAULT_RESTORED)
                    if not out_txt.lower().endswith(".txt"):
                        out_txt += ".txt"
                    with open(out_txt, "w", encoding="utf-8") as f:
                        f.write(decrypted)
                    print(f"Файл збережено: {out_txt}")
            except InvalidToken:
                print("\nПОМИЛКА (InvalidToken): невірний пароль або дані пошкоджено.")
            except (OSError, ValueError, UnicodeError) as error:
                print(f"\nНе вдалося відновити: {error}")

        elif choice == "3":
            print("\n--- Тест 2: неправильний ключ ---")
            stego_path = ask_path("Шлях до стегоконтейнера", last_stego_path)
            wrong_pass = input("Введіть пароль: ").strip()

            try:
                extracted = extract_message(stego_path)
                Fernet(derive_key(wrong_pass)).decrypt(extracted.encode("utf-8"))
                print("ПОМИЛКА: дані вдалося розшифрувати!")
            except InvalidToken:
                print("ЗАБЛОКОВАНО (InvalidToken): хибний ключ відхилено.")
            except (OSError, ValueError, UnicodeError) as error:
                print(f"Помилка: {error}")

        elif choice == "4":
            print("\n--- Тест 3: атака модифікації ---")
            stego_path = ask_path("Шлях до стегоконтейнера", last_stego_path)
            password = input("Введіть пароль: ").strip()

            try:
                extracted = extract_message(stego_path)
                # зміна останнього символу шифротексту
                tampered = extracted[:-1] + ("A" if extracted[-1] != "A" else "B")
                Fernet(derive_key(password)).decrypt(tampered.encode("utf-8"))
                print("ПОМИЛКА: підміну не виявлено!")
            except InvalidToken:
                print("ЗАБЛОКОВАНО (InvalidToken): HMAC виявив порушення цілісності.")
            except (OSError, ValueError, UnicodeError) as error:
                print(f"Помилка: {error}")

        elif choice == "5":
            print("\n--- Тест 4: перестиснення в JPEG ---")
            stego_path = ask_path("Шлях до стегоконтейнера", last_stego_path)
            try:
                Image.open(stego_path).convert("RGB").save(DEFAULT_JPG, "JPEG", quality=90)
                extract_message(DEFAULT_JPG)
                print("Дані несподівано збереглися.")
            except ValueError as error:
                print(f"ДАНІ ВТРАЧЕНО: {error} (стиснення з втратами зруйнувало молодші біти).")
            except OSError as error:
                print(f"Помилка: {error}")

        elif choice == "0":
            print("\nПрограму завершено.")
            break

        else:
            print("\nНевірний вибір. Введіть число від 0 до 5.")


if __name__ == "__main__":
    main()
