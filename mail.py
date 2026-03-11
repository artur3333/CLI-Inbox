import imaplib
import smtplib
import email

from email.header import decode_header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from utils import print_error, print_info



def connect(email, password):
    connection = imaplib.IMAP4_SSL("imap.gmail.com", 993)

    connection.login(email, password)
    connection.user = email
    connection.password = password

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


def get_inbox(connection, label="INBOX"):
    if " " in label:
        without_spaces = f'"{label}"'
    else:
        without_spaces = label

    result, _ = connection.select(without_spaces)

    if result != "OK":
        print_error(f"Failed: {label}")
        return []

    result, data = connection.search(None, "ALL")

    ids = data[0].split()
    if not ids:
        return []
    
    ids = ids[-20:]
    ids.reverse()

    emails = []
    for id in ids:
        result, data = connection.fetch(id, "(FLAGS BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")

        if result != "OK":
            continue

        if not data or not data[0] or not data[0][1]:
            continue
        
        header_flags = data[0][0]
        header_data = data[0][1]
        message = email.message_from_bytes(header_data)

        emails.append({
            "id": id.decode(),
            "from": clean_mail(message["From"]),
            "subject": clean_mail(message["Subject"] or ""),
            "date": message["Date"],
            "flags": header_flags.decode()
        })

    return emails
    

def get_email(connection, email_id, label="INBOX"):
    if " " in label:
        without_spaces = f'"{label}"'
    else:
        without_spaces = label

    connection.select(without_spaces)
    
    result, data = connection.fetch(email_id, "RFC822")

    if result != "OK":
        return None
    
    if not data or not data[0] or not data[0][1]:
        return None
    
    header_data = data[0][1]
    message = email.message_from_bytes(header_data)

    mail_body = ""
    if message.is_multipart():
        for part in message.walk():

            type = part.get_content_type()
            disposition = str(part.get("Content-Disposition"))
            
            if type == "text/plain" and "attachment" not in disposition:
                payload = part.get_payload(decode=True)
                mail_body = payload.decode("utf-8", errors="replace")
                break

    else:
        payload = message.get_payload(decode=True)
        mail_body = payload.decode("utf-8", errors="replace")

    email_data = {
        "id": email_id,
        "message_id": message["Message-ID"],
        "references": message["References"],
        "subject": clean_mail(message["Subject"] or ""),
        "from": clean_mail(message["From"]),
        "to": clean_mail(message["To"]),
        "date": message["Date"],
        "body": mail_body.strip(),
    }

    return email_data


def send_email(connection, to, subject, body, reply_to=None, parents=""):
    try:
        message = MIMEMultipart()
        message["From"] = connection.user
        message["To"] = to
        message["Subject"] = subject

        if reply_to:
            if not reply_to.startswith("<") and not reply_to.endswith(">"):
                reply_to = f"<{reply_to}>"

            message["In-Reply-To"] = reply_to

            full_references = f"{parents} {reply_to}".strip()
            message["References"] = full_references

        message.attach(MIMEText(body, "plain"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(connection.user, connection.password)
            server.send_message(message)
            return True

    except smtplib.SMTPRecipientsRefused:
        print_error(f"Invalid recipient email address: {to}")
        return False
    
    except Exception as e:
        print_error(f"Failed to send email: {str(e)}")
        return False


def get_labels(connection):
    result, data = connection.list()

    labels = []
    if result == "OK":
        for item in data:
            parts = item.decode().split(' "/" ')
            if len(parts) == 2:
                label = parts[1].strip('"')
                name = label

                if name == "[Gmail]":
                    continue
                
                if name.startswith("[Gmail]/"):
                    name = label[len("[Gmail]/"):]

                labels.append({"name": label, "display": name})

    return labels


def mark_as_read(connection, email_id, label="INBOX"):
    if " " in label:
        without_spaces = f'"{label}"'
    else:
        without_spaces = label

    connection.select(without_spaces)
    connection.store(email_id, "+FLAGS", "\\Seen")


def search_emails(connection, query, label="INBOX"):
    if " " in label:
        without_spaces = f'"{label}"'
    else:
        without_spaces = label

    connection.select(without_spaces)

    result, data = connection.search(None, f'X-GM-RAW "{query}"')

    ids = data[0].split()
    if not ids:
        return []

    ids = ids[-20:]
    ids.reverse()

    emails = []
    for id in ids:
        result, data = connection.fetch(id, "(FLAGS BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")

        if result != "OK":
            continue

        if not data or not data[0] or not data[0][1]:
            continue

        header_flags = data[0][0]
        header_data = data[0][1]
        message = email.message_from_bytes(header_data)

        emails.append({
            "id": id.decode(),
            "from": clean_mail(message["From"]),
            "subject": clean_mail(message["Subject"] or ""),
            "date": message["Date"],
            "flags": header_flags.decode()
        })

    return emails
