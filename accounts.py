"""Local access controls. The Windows profile owns the database."""
import hashlib
import hmac
import ipaddress
import re
import secrets
import sqlite3


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS users(
        username TEXT PRIMARY KEY COLLATE NOCASE,
        salt BLOB NOT NULL, digest BLOB NOT NULL,
        role TEXT CHECK(role IN ('Admin','Technician')) NOT NULL)""")


def digest(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 600000)


def register(db, name, password, actor=None):
    name = name.strip()
    if not re.fullmatch(r'[a-zA-Z0-9_.-]{3,32}', name):
        raise ValueError('Use 3–32 letters, digits, dots, underscores or hyphens.')
    if len(password.strip()) < 12:
        raise ValueError('Choose a password with at least 12 characters.')
    salt = secrets.token_bytes(16)
    with db:
        db.execute('BEGIN IMMEDIATE')
        first = not db.execute('SELECT 1 FROM users').fetchone()
        if not first and actor != 'Admin':
            raise ValueError('An administrator must create additional accounts.')
        try:
            db.execute('INSERT INTO users VALUES (?,?,?,?)',
                       (name, salt, digest(password,salt), 'Admin' if first else 'Technician'))
        except sqlite3.IntegrityError:
            raise ValueError('That username is already taken.') from None


def login(db, name, password):
    row = db.execute('SELECT salt,digest,role FROM users WHERE username=?',
                     (name.strip(),)).fetchone()
    if row and hmac.compare_digest(row[1], digest(password,row[0])):
        return row[2]
    raise ValueError('Check your username and password.')


def save_device(db, role, values, key=None):
    if role != 'Admin':
        raise ValueError('Only administrators can manage devices.')
    name, host, port, category, interval = values
    host = host.strip().lower().rstrip('.')
    if not name.strip() or not 5 <= interval <= 3600 or not 0 <= port <= 65535:
        raise ValueError('Check the name, port and interval.')
    try:
        host = str(ipaddress.ip_address(host))
    except ValueError:
        if (len(host)>253 or re.fullmatch(r'[0-9.]+',host) or
                any(not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',part)
                    for part in host.split('.'))):
            raise ValueError('Enter an IP address or hostname without a URL or path.') from None
    data = (name.strip(),host,port,category,interval)
    try:
        with db:
            if key is None:
                db.execute('INSERT INTO endpoints(name,host,port,category,interval_s) VALUES(?,?,?,?,?)', data)
            else:
                db.execute('UPDATE endpoints SET name=?,host=?,port=?,category=?,interval_s=? WHERE id=?',data+(key,))
    except sqlite3.IntegrityError:
        raise ValueError('That address and port are already registered.') from None
