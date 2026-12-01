from model import HotelModel, DatabaseOperationError
from view import ConsoleView


class AppController:
    MAP = {"1": "Room_type", "2": "Room", "3": "Guest", "4": "Booking"}

    def __init__(self, model: HotelModel, view: ConsoleView) -> None:
        self.model = model
        self.view = view

    def run(self) -> None:
        while True:
            self.view.main_menu()
            cmd = self.view.ask("Вибір: ")
            try:
                if cmd == "1":
                    self._view()
                elif cmd == "2":
                    self._insert()
                elif cmd == "3":
                    self._update()
                elif cmd == "4":
                    self._delete()
                elif cmd == "5":
                    self._generate()
                elif cmd == "6":
                    h, r, ms = self.model.search_1(
                        self.view.ask("Дата заїзду від (РРРР-ММ-ДД): "),
                        self.view.ask("Дата заїзду до (РРРР-ММ-ДД): "),
                        self.view.ask("Шаблон ПІБ: "),
                    )
                    self.view.table(h, r, ms)
                elif cmd == "7":
                    h, r, ms = self.model.search_2(
                        self.view.ask("Шаблон типу номера: "),
                        float(self.view.ask("Мін. ціна: ")),
                        float(self.view.ask("Макс. ціна: ")),
                    )
                    self.view.table(h, r, ms)
                elif cmd == "8":
                    h, r, ms = self.model.search_3(
                        self.view.ask("Шаблон email: "),
                        int(self.view.ask("Мін. кількість бронювань: ")),
                    )
                    self.view.table(h, r, ms)
                elif cmd == "0":
                    break
                else:
                    self.view.error("Невірний пункт меню.")
            except DatabaseOperationError as e:
                self.view.error(str(e))
            except ValueError:
                self.view.error("Некоректне числове значення.")

    def _pick_table(self) -> str | None:
        self.view.table_menu()
        t = self.MAP.get(self.view.ask("Номер таблиці: "))
        if not t:
            self.view.error("Невірна таблиця.")
        return t

    def _view(self) -> None:
        t = self._pick_table()
        if not t:
            return
        raw = self.view.ask("Ліміт рядків (Enter = 20): ")
        h, r = self.model.get_all(t, int(raw) if raw else 20)
        self.view.table(h, r)

    def _insert(self) -> None:
        t = self._pick_table()
        if not t:
            return
        vals = {}
        for col in self.model.TABLES[t]:
            if col == self.model.PK[t]:
                continue
            v = self.view.ask(f"{col}: ")
            if not v:
                self.view.error(f"Поле {col} не може бути порожнім.")
                return
            vals[col] = int(v) if col.endswith("_id") else v
        new_id = self.model.insert_row(t, vals)
        self.view.info(f"Додано запис з ID = {new_id}")

    def _update(self) -> None:
        t = self._pick_table()
        if not t:
            return
        rid = int(self.view.ask("ID запису: "))
        upd = {}
        for col in self.model.TABLES[t]:
            if col == self.model.PK[t]:
                continue
            v = self.view.ask(f"Нове значення {col} (Enter — пропустити): ")
            if v:
                upd[col] = int(v) if col.endswith("_id") else v
        cnt = self.model.update_row(t, rid, upd)
        self.view.info(f"Оновлено рядків: {cnt}") if cnt else self.view.error("Запис не знайдено.")

    def _delete(self) -> None:
        t = self._pick_table()
        if not t:
            return
        rid = int(self.view.ask("ID запису для видалення: "))
        cnt = self.model.delete_row(t, rid)
        self.view.info(f"Видалено рядків: {cnt}") if cnt else self.view.error("Запис не знайдено.")

    def _generate(self) -> None:
        print("\n1. Guest | 2. Room | 3. Booking")
        ch = self.view.ask("Таблиця: ")
        n = int(self.view.ask("Кількість записів: "))
        if n <= 0:
            self.view.error("Кількість має бути > 0.")
            return
        if ch == "1":
            ms = self.model.generate_guests(n)
        elif ch == "2":
            ms = self.model.generate_rooms(n)
        elif ch == "3":
            ms = self.model.generate_bookings(n)
        else:
            self.view.error("Невірний вибір.")
            return
        self.view.info(f"Згенеровано {n} записів за {ms:.2f} мс.")