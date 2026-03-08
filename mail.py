import imaplib
import email
from email.header import decode_header


def connect(email, password):
    connection = imaplib.IMAP4_SSL("imap.gmail.com", 993)

    connection.login(email, password)
    return connection


def disconnect(connection):
    connection.logout()


def clean_mail(string):
    parts = decode_header(string)
    
    result = ""
    for part, encoding in parts:
        if isinstance(part, bytes):
            result += part.decode(encoding or "utf-8", errors="replace")

        else:
            result += part

    return result


def get_inbox(connection):
    connection.select("inbox")

    result, data = connection.search(None, "ALL")

    ids = data[0].split()
    if not ids:
        return []
    
    ids = ids[-10:]
    ids.reverse()

    emails = []
    for id in ids:
        result, data = connection.fetch(id, "(FLAGS BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")

        if result != "OK":
            continue

        if not data or not data[0] or not data[0][1]:
            continue

        header_data = data[0][1]
        message = email.message_from_bytes(header_data)

        emails.append({
            "id": id.decode(),
            "from": clean_mail(message.get("From", "")),
            "subject": clean_mail(message.get("Subject", "")),
            "date": message.get("Date", ""),
        })

    return emails
        
