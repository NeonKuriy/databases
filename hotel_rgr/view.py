class ConsoleView:
    @staticmethod
    def main_menu() -> None:
        print("\n=== БРОНЮВАННЯ ГОТЕЛЮ ===")
        print("1. Перегляд таблиці")
        print("2. Додавання запису")
        print("3. Редагування запису")
        print("4. Видалення запису")
        print("5. Генерація тестових даних (SQL)")
        print("6. Пошук 1: Бронювання за датами і ПІБ")
        print("7. Пошук 2: Кімнати за типом і ціною")
        print("8. Пошук 3: Статистика по гостях (GROUP BY)")
        print("0. Вихід")

    @staticmethod
    def table_menu() -> None:
        print("\nТаблиці: 1. Room_type | 2. Room | 3. Guest | 4. Booking")

    @staticmethod
    def ask(text: str) -> str:
        return input(text).strip()

    @staticmethod
    def info(msg: str) -> None:
        print(f"\n[OK] {msg}")

    @staticmethod
    def error(msg: str) -> None:
        print(f"\n[ПОМИЛКА] {msg}")

    @staticmethod
    def table(headers: list[str], rows: list[tuple], ms: float | None = None) -> None:
        if not rows:
            print("\nЗаписів не знайдено.")
            if ms is not None:
                print(f"Час виконання: {ms:.3f} мс")
            return
        data = [[str(c) for c in r] for r in rows]
        w = [max(len(headers[i]), max(len(r[i]) for r in data)) for i in range(len(headers))]
        line = "+-" + "-+-".join("-" * x for x in w) + "-+"
        print("\n" + line)
        print("| " + " | ".join(headers[i].ljust(w[i]) for i in range(len(headers))) + " |")
        print(line)
        for r in data:
            print("| " + " | ".join(r[i].ljust(w[i]) for i in range(len(headers))) + " |")
        print(line)
        if ms is not None:
            print(f"Час виконання: {ms:.3f} мс")