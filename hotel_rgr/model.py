import os
import time
import psycopg
from psycopg import errors
from dotenv import load_dotenv

load_dotenv()


class DatabaseOperationError(Exception):
    pass


class HotelModel:
    TABLES = {
        "Room_type": ["type_id", "type_name", "price_per_night"],
        "Room": ["room_id", "room_number", "type_id"],
        "Guest": ["guest_id", "full_name", "phone", "email"],
        "Booking": ["booking_id", "guest_id", "room_id", "check_in_date", "check_out_date"],
    }

    PK = {
        "Room_type": "type_id",
        "Room": "room_id",
        "Guest": "guest_id",
        "Booking": "booking_id",
    }

    @staticmethod
    def _connect() -> psycopg.Connection:
        return psycopg.connect(
            host=os.getenv("PGHOST", "localhost"),
            port=int(os.getenv("PGPORT", "5432")),
            dbname=os.getenv("PGDATABASE", "postgres"),
            user=os.getenv("PGUSER", "postgres"),
            password=os.getenv("PGPASSWORD", ""),
        )

    @staticmethod
    def _err_msg(err: psycopg.Error) -> str:
        if isinstance(err, errors.ForeignKeyViolation):
            return "Помилка зовнішнього ключа: пов'язаний запис не існує або на рядок посилаються інші таблиці."
        if isinstance(err, errors.UniqueViolation):
            return "Помилка унікальності: запис із таким ключем уже існує."
        if isinstance(err, errors.NotNullViolation):
            return "Помилка NOT NULL: обов'язкове поле не може бути порожнім."
        if isinstance(err, errors.CheckViolation):
            return "Помилка обмеження CHECK: значення не відповідає правилам таблиці."
        if isinstance(err, errors.InvalidTextRepresentation):
            return "Помилка типу даних: введено некоректне значення."
        if isinstance(err, errors.DatetimeFieldOverflow):
            return "Помилка дати: очікується формат РРРР-ММ-ДД."
        if isinstance(err, errors.OperationalError):
            return "Не вдалося підключитися до PostgreSQL. Перевірте .env."
        return "Помилка бази даних під час виконання операції."

    def _next_id(self, cur: psycopg.Cursor, table: str) -> int:
        pk = self.PK[table]
        cur.execute(f'SELECT COALESCE(MAX("{pk}"), 0) + 1 FROM public."{table}";')
        return cur.fetchone()[0]

    def get_all(self, table: str, limit: int = 20) -> tuple[list[str], list[tuple]]:
        cols = self.TABLES[table]
        pk = self.PK[table]
        col_sql = ", ".join(f'"{c}"' for c in cols)
        sql = f'SELECT {col_sql} FROM public."{table}" ORDER BY "{pk}" ASC LIMIT %s;'
        try:
            with self._connect() as conn, conn.cursor() as cur:
                cur.execute(sql, (limit,))
                return cols, cur.fetchall()
        except psycopg.Error as e:
            raise DatabaseOperationError(self._err_msg(e)) from e

    def insert_row(self, table: str, values: dict) -> int:
        cols = [c for c in self.TABLES[table] if c != self.PK[table]]
        pk = self.PK[table]
        col_sql = ", ".join([f'"{pk}"'] + [f'"{c}"' for c in cols])
        placeholders = ", ".join(["%s"] * (len(cols) + 1))
        sql = f'INSERT INTO public."{table}" ({col_sql}) VALUES ({placeholders});'
        try:
            with self._connect() as conn, conn.cursor() as cur:
                new_id = self._next_id(cur, table)
                params = [new_id] + [values[c] for c in cols]
                cur.execute(sql, params)
                conn.commit()
                return new_id
        except psycopg.Error as e:
            raise DatabaseOperationError(self._err_msg(e)) from e

    def update_row(self, table: str, record_id: int, updates: dict) -> int:
        if not updates:
            raise DatabaseOperationError("Не вказано полів для оновлення.")
        pk = self.PK[table]
        set_sql = ", ".join(f'"{k}" = %s' for k in updates)
        sql = f'UPDATE public."{table}" SET {set_sql} WHERE "{pk}" = %s;'
        try:
            with self._connect() as conn, conn.cursor() as cur:
                cur.execute(sql, list(updates.values()) + [record_id])
                conn.commit()
                return cur.rowcount
        except psycopg.Error as e:
            raise DatabaseOperationError(self._err_msg(e)) from e

    def delete_row(self, table: str, record_id: int) -> int:
        pk = self.PK[table]
        sql = f'DELETE FROM public."{table}" WHERE "{pk}" = %s;'
        try:
            with self._connect() as conn, conn.cursor() as cur:
                cur.execute(sql, (record_id,))
                conn.commit()
                return cur.rowcount
        except psycopg.Error as e:
            raise DatabaseOperationError(self._err_msg(e)) from e

    def generate_guests(self, count: int) -> float:
        sql = '''
            WITH m AS (SELECT COALESCE(MAX(guest_id), 0) AS base FROM public."Guest"),
            fn AS (SELECT ARRAY['Іван','Марія','Олександр','Ольга','Дмитро','Анна'] AS a),
            ln AS (SELECT ARRAY['Шевченко','Коваленко','Петренко','Бондаренко','Мельник'] AS a)
            INSERT INTO public."Guest" ("guest_id", "full_name", "phone", "email")
            SELECT
                m.base + gs,
                fn.a[1 + trunc(random() * 6)::int] || ' ' || ln.a[1 + trunc(random() * 5)::int] || ' #' || gs,
                '+380' || lpad(trunc(500000000 + random() * 499999999)::bigint::text, 9, '0'),
                lower(chr(97 + trunc(random() * 26)::int) || chr(97 + trunc(random() * 26)::int))
                    || '_' || (m.base + gs) || '@hotel.ua'
            FROM generate_series(1, %s) gs
            CROSS JOIN m CROSS JOIN fn CROSS JOIN ln;
        '''
        t0 = time.perf_counter()
        try:
            with self._connect() as conn, conn.cursor() as cur:
                cur.execute(sql, (count,))
                conn.commit()
        except psycopg.Error as e:
            raise DatabaseOperationError(self._err_msg(e)) from e
        return (time.perf_counter() - t0) * 1000.0

    def generate_rooms(self, count: int) -> float:
        sql = '''
            WITH m AS (SELECT COALESCE(MAX(room_id), 0) AS base FROM public."Room"),
            t AS (SELECT array_agg(type_id) AS a, count(*) AS cnt FROM public."Room_type")
            INSERT INTO public."Room" ("room_id", "room_number", "type_id")
            SELECT
                m.base + gs,
                (100 + ((m.base + gs) %% 900))::text || '-' || chr(65 + trunc(random() * 26)::int),
                t.a[1 + trunc(random() * t.cnt)::int]
            FROM generate_series(1, %s) gs
            CROSS JOIN m CROSS JOIN t
            WHERE t.cnt > 0;
        '''
        t0 = time.perf_counter()
        try:
            with self._connect() as conn, conn.cursor() as cur:
                cur.execute(sql, (count,))
                if cur.rowcount == 0:
                    raise DatabaseOperationError("Таблиця Room_type порожня.")
                conn.commit()
        except psycopg.Error as e:
            raise DatabaseOperationError(self._err_msg(e)) from e
        return (time.perf_counter() - t0) * 1000.0

    def generate_bookings(self, count: int) -> float:
        sql = '''
            WITH m AS (SELECT COALESCE(MAX(booking_id), 0) AS base FROM public."Booking"),
            g AS (SELECT array_agg(guest_id) AS a, count(*) AS cnt FROM public."Guest"),
            r AS (SELECT array_agg(room_id) AS a, count(*) AS cnt FROM public."Room"),
            s AS (
                SELECT gs,
                       (DATE '2026-01-01' + trunc(random() * 365)::int) AS d_in,
                       (1 + trunc(random() * 14)::int) AS nights
                FROM generate_series(1, %s) gs
            )
            INSERT INTO public."Booking" ("booking_id", "guest_id", "room_id", "check_in_date", "check_out_date")
            SELECT
                m.base + s.gs,
                g.a[1 + trunc(random() * g.cnt)::int],
                r.a[1 + trunc(random() * r.cnt)::int],
                s.d_in,
                s.d_in + s.nights
            FROM s CROSS JOIN m CROSS JOIN g CROSS JOIN r
            WHERE g.cnt > 0 AND r.cnt > 0;
        '''
        t0 = time.perf_counter()
        try:
            with self._connect() as conn, conn.cursor() as cur:
                cur.execute(sql, (count,))
                if cur.rowcount == 0:
                    raise DatabaseOperationError("Таблиці Guest або Room порожні.")
                conn.commit()
        except psycopg.Error as e:
            raise DatabaseOperationError(self._err_msg(e)) from e
        return (time.perf_counter() - t0) * 1000.0

    def search_1(self, date_from: str, date_to: str, name_like: str) -> tuple[list[str], list[tuple], float]:
        sql = '''
            SELECT b.booking_id, g.full_name, r.room_number, b.check_in_date, b.check_out_date
            FROM public."Booking" b
            JOIN public."Guest" g ON b.guest_id = g.guest_id
            JOIN public."Room" r ON b.room_id = r.room_id
            WHERE b.check_in_date BETWEEN %s AND %s
              AND g.full_name ILIKE %s
            ORDER BY b.check_in_date ASC
            LIMIT 50;
        '''
        t0 = time.perf_counter()
        try:
            with self._connect() as conn, conn.cursor() as cur:
                cur.execute(sql, (date_from, date_to, f"%{name_like}%"))
                rows = cur.fetchall()
        except psycopg.Error as e:
            raise DatabaseOperationError(self._err_msg(e)) from e
        return ["booking_id", "full_name", "room_number", "check_in_date", "check_out_date"], rows, (time.perf_counter() - t0) * 1000.0

    def search_2(self, type_like: str, min_price: float, max_price: float) -> tuple[list[str], list[tuple], float]:
        sql = '''
            SELECT r.room_id, r.room_number, rt.type_name, rt.price_per_night
            FROM public."Room" r
            JOIN public."Room_type" rt ON r.type_id = rt.type_id
            WHERE rt.type_name ILIKE %s
              AND CAST(rt.price_per_night AS NUMERIC) BETWEEN %s AND %s
            ORDER BY CAST(rt.price_per_night AS NUMERIC) ASC
            LIMIT 50;
        '''
        t0 = time.perf_counter()
        try:
            with self._connect() as conn, conn.cursor() as cur:
                cur.execute(sql, (f"%{type_like}%", min_price, max_price))
                rows = cur.fetchall()
        except psycopg.Error as e:
            raise DatabaseOperationError(self._err_msg(e)) from e
        return ["room_id", "room_number", "type_name", "price_per_night"], rows, (time.perf_counter() - t0) * 1000.0

    def search_3(self, email_like: str, min_bookings: int) -> tuple[list[str], list[tuple], float]:
        sql = '''
            SELECT
                g.guest_id,
                g.full_name,
                g.email,
                COUNT(b.booking_id) AS total_bookings,
                SUM((b.check_out_date - b.check_in_date) * CAST(rt.price_per_night AS NUMERIC)) AS total_spent
            FROM public."Guest" g
            JOIN public."Booking" b ON g.guest_id = b.guest_id
            JOIN public."Room" r ON b.room_id = r.room_id
            JOIN public."Room_type" rt ON r.type_id = rt.type_id
            WHERE g.email ILIKE %s
            GROUP BY g.guest_id, g.full_name, g.email
            HAVING COUNT(b.booking_id) >= %s
            ORDER BY total_bookings DESC
            LIMIT 50;
        '''
        t0 = time.perf_counter()
        try:
            with self._connect() as conn, conn.cursor() as cur:
                cur.execute(sql, (f"%{email_like}%", min_bookings))
                rows = cur.fetchall()
        except psycopg.Error as e:
            raise DatabaseOperationError(self._err_msg(e)) from e
        return ["guest_id", "full_name", "email", "total_bookings", "total_spent"], rows, (time.perf_counter() - t0) * 1000.0