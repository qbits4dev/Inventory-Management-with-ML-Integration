import base64
import datetime
import hashlib
import hmac
import json
import os
import sqlite3
import uuid


TABLE_COLUMNS = {
    "items": {"id", "name", "brand", "size", "variety", "price", "stock", "gst", "created_at"},
    "parties": {
        "id",
        "name",
        "name_lower",
        "gst_number",
        "customer_email",
        "phone_number",
        "billing_address",
        "shipping_address",
        "vehicle_number",
        "eway_number",
        "created_at",
    },
    "sales": {
        "id",
        "party_name",
        "billing_address",
        "shipping_address",
        "vehicle_number",
        "eway_number",
        "gst_number",
        "items",
        "subtotal",
        "cgst",
        "sgst",
        "igst",
        "is_igst",
        "grand_total",
        "advance_payment",
        "balance_due",
        "notes",
        "status",
        "doc_type",
        "invoice_number",
        "created_at",
    },
    "counters": {"name", "value"},
    "users": {"id", "email", "password_salt", "password_hash", "name", "role", "created_at"},
}


def _now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _parse_datetime(value):
    if not value:
        return None
    if isinstance(value, datetime.datetime):
        return value
    try:
        return datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None


def _serialize(value):
    if isinstance(value, datetime.datetime):
        return value.isoformat()
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, bool):
        return int(value)
    return value


class DocumentSnapshot:
    def __init__(self, database, collection_name, row):
        self._database = database
        self._collection_name = collection_name
        self._row = row
        self.exists = row is not None
        if row is None:
            self.id = None
        elif "id" in row.keys():
            self.id = row["id"]
        else:
            self.id = row["name"]
        self.reference = DocumentReference(database, collection_name, self.id)

    def to_dict(self):
        if self._row is None:
            return {}
        return self._database._deserialize_row(self._collection_name, self._row)

    def get(self, field, default=None):
        return self.to_dict().get(field, default)


class DocumentReference:
    def __init__(self, database, collection_name, document_id):
        self._database = database
        self.collection_name = collection_name
        self.id = document_id

    def get(self, transaction=None):
        return self._database._get_document(self.collection_name, self.id)

    def update(self, data):
        return self._database._update_document(self.collection_name, self.id, data)

    def set(self, data):
        if self._database._get_document(self.collection_name, self.id).exists:
            return self.update(data)
        return self._database._insert_document(self.collection_name, self.id, data)

    def delete(self):
        return self._database._delete_document(self.collection_name, self.id)


class CollectionQuery:
    def __init__(self, database, collection_name):
        self._database = database
        self._collection_name = collection_name
        self._filters = []
        self._limit = None
        self._order_field = None
        self._order_direction = "ASCENDING"

    def where(self, field, operator, value):
        if operator != "==":
            raise ValueError("Only equality filters are supported")
        self._filters.append((field, value))
        return self

    def limit(self, limit):
        self._limit = max(0, int(limit))
        return self

    def order_by(self, field, direction="ASCENDING"):
        self._order_field = field
        self._order_direction = direction
        return self

    def stream(self):
        return self._database._stream_collection(
            self._collection_name,
            self._filters,
            self._limit,
            self._order_field,
            self._order_direction,
        )


class CollectionReference(CollectionQuery):
    def __init__(self, database, collection_name):
        super().__init__(database, collection_name)

    def document(self, document_id):
        return DocumentReference(self._database, self._collection_name, document_id)

    def add(self, data):
        document_id = str(uuid.uuid4())
        self._database._insert_document(self._collection_name, document_id, data)
        return None, DocumentReference(self._database, self._collection_name, document_id)


class Batch:
    def __init__(self, database):
        self._database = database
        self._updates = []

    def update(self, reference, data):
        self._updates.append((reference, data))

    def commit(self):
        connection = self._database._connect()
        try:
            connection.execute("BEGIN")
            for reference, data in self._updates:
                self._database._update_document(
                    reference.collection_name,
                    reference.id,
                    data,
                    connection=connection,
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

class LocalDatabase:
    def collection(self, collection_name):
        if collection_name not in TABLE_COLUMNS:
            raise ValueError("Unknown collection")
        return CollectionReference(self, collection_name)

    def batch(self):
        return Batch(self)

    def _deserialize_row(self, collection_name, row):
        data = {}
        for key in row.keys():
            if key == "id":
                continue
            value = row[key]
            if key == "items" and isinstance(value, str):
                try:
                    value = json.loads(value)
                except json.JSONDecodeError:
                    value = []
            elif key == "is_igst":
                value = bool(value)
            elif key == "created_at":
                value = _parse_datetime(value)
            data[key] = value
        return data

    def _insert_document(self, collection_name, document_id, data):
        connection = self._connect()
        try:
            connection.execute("BEGIN")
            self._insert_document_with_connection(
                connection,
                collection_name,
                document_id,
                data,
            )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
        return DocumentReference(self, collection_name, document_id)

    def _insert_document_with_connection(self, connection, collection_name, document_id, data):
        allowed = TABLE_COLUMNS[collection_name]
        record = dict(data)

        if collection_name == "counters":
            record["name"] = document_id
        elif "id" in allowed:
            record["id"] = document_id

        if collection_name in {"items", "parties", "sales", "users"}:
            record.setdefault("created_at", _now_iso())
        if collection_name == "parties" and "name" in record:
            record.setdefault("name_lower", str(record["name"]).lower())

        record = {
            key: _serialize(value)
            for key, value in record.items()
            if key in allowed
        }
        if not record:
            return

        columns = ", ".join(record.keys())
        placeholders = ", ".join("?" for _ in record)
        connection.execute(
            f"INSERT INTO {collection_name} ({columns}) VALUES ({placeholders})",
            tuple(record.values()),
        )

    def _update_document(self, collection_name, document_id, data, connection=None):
        if connection is None:
            connection = self._connect()
            should_close = True
        else:
            should_close = False

        try:
            if connection.in_transaction is False:
                connection.execute("BEGIN")
            self._update_document_with_connection(
                connection,
                collection_name,
                document_id,
                data,
            )
            if should_close:
                connection.commit()
        except Exception:
            if should_close:
                connection.rollback()
            raise
        finally:
            if should_close:
                connection.close()

    def _update_document_with_connection(self, connection, collection_name, document_id, data):
        allowed = TABLE_COLUMNS[collection_name]
        record = {
            key: _serialize(value)
            for key, value in data.items()
            if key in allowed
            and key != "id"
            and (collection_name != "counters" or key != "name")
        }
        if collection_name == "parties" and "name" in data:
            record["name_lower"] = str(data["name"]).lower()
        if not record:
            return

        assignments = ", ".join(f"{key} = ?" for key in record)
        id_column = "name" if collection_name == "counters" else "id"
        connection.execute(
            f"UPDATE {collection_name} SET {assignments} WHERE {id_column} = ?",
            tuple(record.values()) + (document_id,),
        )

    def _delete_document(self, collection_name, document_id):
        connection = self._connect()
        try:
            id_column = "name" if collection_name == "counters" else "id"
            connection.execute(
                f"DELETE FROM {collection_name} WHERE {id_column} = ?",
                (document_id,),
            )
            connection.commit()
        finally:
            connection.close()

    def _get_document(self, collection_name, document_id):
        connection = self._connect()
        try:
            id_column = "name" if collection_name == "counters" else "id"
            row = connection.execute(
                f"SELECT * FROM {collection_name} WHERE {id_column} = ?",
                (document_id,),
            ).fetchone()
            return DocumentSnapshot(self, collection_name, row)
        finally:
            connection.close()

    def _stream_collection(self, collection_name, filters, limit_count, order_field, order_direction):
        connection = self._connect()
        try:
            allowed = TABLE_COLUMNS[collection_name]
            id_column = "name" if collection_name == "counters" else "id"
            query = f"SELECT * FROM {collection_name}"
            parameters = []

            clauses = []
            for field, value in filters:
                if field not in allowed:
                    clauses.append("0")
                else:
                    clauses.append(f"{field} = ?")
                    parameters.append(_serialize(value))
            if clauses:
                query += " WHERE " + " AND ".join(clauses)

            if order_field in allowed:
                direction = "DESC" if str(order_direction).upper() in {"DESC", "DESCENDING"} else "ASC"
                query += f" ORDER BY {order_field} {direction}"

            if limit_count is not None:
                query += " LIMIT ?"
                parameters.append(limit_count)

            rows = connection.execute(query, tuple(parameters)).fetchall()
            return [DocumentSnapshot(self, collection_name, row) for row in rows]
        finally:
            connection.close()

    def _ensure_environment_admin(self):
        email = os.environ.get("ADMIN_EMAIL", "admin@example.com").strip().lower()
        password = os.environ.get("ADMIN_PASSWORD", "AdminPass123!") or "AdminPass123!"
        if not email:
            email = "admin@example.com"
        self.ensure_user(email, password, "Admin")

    def _hash_password(self, password, salt):
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            200000,
        )
        return base64.b64encode(digest).decode("ascii")

    def ensure_user(self, email, password, name="Admin"):
        email = email.strip().lower()
        salt = os.urandom(16)
        password_hash = self._hash_password(password, salt)
        salt_text = base64.b64encode(salt).decode("ascii")
        connection = self._connect()
        try:
            connection.execute(
                """
                INSERT INTO users (
                    id,
                    email,
                    password_salt,
                    password_hash,
                    name,
                    role,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(email) DO UPDATE SET
                    password_salt = excluded.password_salt,
                    password_hash = excluded.password_hash,
                    name = excluded.name,
                    role = excluded.role
                """,
                (
                    str(uuid.uuid4()),
                    email,
                    salt_text,
                    password_hash,
                    name,
                    "admin",
                    _now_iso(),
                ),
            )
            connection.commit()
        finally:
            connection.close()

    def verify_user(self, email, password):
        connection = self._connect()
        try:
            row = connection.execute(
                """
                SELECT id, email, password_salt, password_hash, name, role
                FROM users
                WHERE email = ?
                """,
                (email.strip().lower(),),
            ).fetchone()
            if row is None:
                return None
            salt = base64.b64decode(row["password_salt"])
            expected = base64.b64decode(row["password_hash"])
            actual = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt,
                200000,
            )
            if not hmac.compare_digest(actual, expected):
                return None
            return {
                "id": row["id"],
                "email": row["email"],
                "name": row["name"],
                "role": row["role"],
            }
        finally:
            connection.close()

    def create_sale(self, sale_data, stock_updates):
        connection = self._connect()
        sale_id = str(uuid.uuid4())
        try:
            connection.execute("BEGIN IMMEDIATE")
            counter = connection.execute(
                "SELECT value FROM counters WHERE name = ?",
                ("invoice_counter",),
            ).fetchone()
            next_number = (counter["value"] if counter else 0) + 1
            connection.execute(
                """
                INSERT INTO counters (name, value) VALUES (?, ?)
                ON CONFLICT(name) DO UPDATE SET value = excluded.value
                """,
                ("invoice_counter", next_number),
            )

            record = dict(sale_data)
            record["id"] = sale_id
            record["invoice_number"] = next_number
            record.setdefault("created_at", _now_iso())
            self._insert_document_with_connection(
                connection,
                "sales",
                sale_id,
                record,
            )

            for item_id, new_stock in stock_updates:
                connection.execute(
                    "UPDATE items SET stock = ? WHERE id = ?",
                    (int(new_stock), item_id),
                )
            connection.commit()
            return sale_id, next_number
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()


    def __init__(self):
        default_database_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "data",
            "inventory.db",
        )
        self.database_path = os.environ.get("DATABASE_PATH", default_database_path)
        if self.database_path != ":memory:":
            os.makedirs(os.path.dirname(self.database_path) or ".", exist_ok=True)
        self._initialize_schema()
        self._ensure_environment_admin()

    def _connect(self):
        connection = sqlite3.connect(self.database_path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 30000")
        if self.database_path != ":memory:":
            connection.execute("PRAGMA journal_mode = WAL")
        return connection

    def _initialize_schema(self):
        connection = self._connect()
        try:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS items (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    brand TEXT NOT NULL DEFAULT '',
                    size TEXT NOT NULL DEFAULT '',
                    variety TEXT NOT NULL DEFAULT '',
                    price REAL NOT NULL DEFAULT 0,
                    stock INTEGER NOT NULL DEFAULT 0,
                    gst REAL NOT NULL DEFAULT 18,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS parties (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    name_lower TEXT NOT NULL,
                    gst_number TEXT NOT NULL DEFAULT '',
                    customer_email TEXT NOT NULL DEFAULT '',
                    phone_number TEXT NOT NULL DEFAULT '',
                    billing_address TEXT NOT NULL DEFAULT '',
                    shipping_address TEXT NOT NULL DEFAULT '',
                    vehicle_number TEXT NOT NULL DEFAULT '',
                    eway_number TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS sales (
                    id TEXT PRIMARY KEY,
                    party_name TEXT NOT NULL DEFAULT '',
                    billing_address TEXT NOT NULL DEFAULT '',
                    shipping_address TEXT NOT NULL DEFAULT '',
                    vehicle_number TEXT NOT NULL DEFAULT '',
                    eway_number TEXT NOT NULL DEFAULT '',
                    gst_number TEXT NOT NULL DEFAULT '',
                    items TEXT NOT NULL DEFAULT '[]',
                    subtotal REAL NOT NULL DEFAULT 0,
                    cgst REAL NOT NULL DEFAULT 0,
                    sgst REAL NOT NULL DEFAULT 0,
                    igst REAL NOT NULL DEFAULT 0,
                    is_igst INTEGER NOT NULL DEFAULT 0,
                    grand_total REAL NOT NULL DEFAULT 0,
                    advance_payment REAL NOT NULL DEFAULT 0,
                    balance_due REAL NOT NULL DEFAULT 0,
                    notes TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'Completed',
                    doc_type TEXT NOT NULL DEFAULT 'Tax Invoice',
                    invoice_number INTEGER,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS counters (
                    name TEXT PRIMARY KEY,
                    value INTEGER NOT NULL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE,
                    password_salt TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            existing_item_columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(items)").fetchall()
            }
            for column_name in ("brand", "size", "variety"):
                if column_name not in existing_item_columns:
                    connection.execute(
                        f"ALTER TABLE items ADD COLUMN {column_name} TEXT NOT NULL DEFAULT ''"
                    )
            connection.commit()
        finally:
            connection.close()


db = LocalDatabase()
