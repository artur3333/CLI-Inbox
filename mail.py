import imaplib
import smtplib
import email
import html2text
import webbrowser
import tempfile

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
    if string is None:
        return ""
    
    parts = decode_header(string)
    
    result = ""
    for part, encoding in parts:
        if isinstance(part, bytes):
            result += part.decode(encoding or "utf-8", errors="replace")

        else:
            result += part

    return result


def get_default_labels(connection):
    result, data = connection.list()
    labels = {}

    for item in data:
        decode = item.decode()
        if "(" not in decode or ")" not in decode:
            continue

        attributes = decode[decode.index("(") + 1:decode.index(")")].lower().split()

        parts = decode.split(' "/" ')
        if len(parts) != 2:
            continue
        name = parts[1].strip('"')

        for attribute in attributes:
            if attribute == "\\inbox":
                labels["INBOX"] = name
            elif attribute == "\\sent":
                labels["sent"] = name
            elif attribute == "\\trash":
                labels["trash"] = name
            elif attribute == "\\drafts":
                labels["drafts"] = name
            elif attribute == "\\spam":
                labels["spam"] = name
            elif attribute == "\\all":
                labels["all"] = name
            elif attribute == "\\flagged":
                labels["starred"] = name
            elif attribute == "\\important":
                labels["important"] = name

    return labels


def get_total_pages(connection, label="INBOX"):
    if " " in label:
        without_spaces = f'"{label}"'
    else:
        without_spaces = label

    connection.select(without_spaces)
    result, data = connection.search(None, "ALL")

    ids = data[0].split()
    total_emails = len(ids)
    emails_per_page = 20

    total_pages = (total_emails + emails_per_page - 1) // emails_per_page

    return max(total_pages, 1)


def get_inbox(connection, label="INBOX", page=1):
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
    
    total_pages = get_total_pages(connection, label)
    ids = data[0].split()
    ids.reverse()

    page = max(1, min(page, total_pages))

    page_ids = ids[(page - 1) * 20:(page - 1) * 20 + 20]

    emails = []
    for id in page_ids:
        result, data = connection.fetch(id, "(FLAGS BODY.PEEK[HEADER.FIELDS (FROM TO SUBJECT DATE)])")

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
            "to": clean_mail(message["To"]),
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
    html_body = ""

    if message.is_multipart():
        for part in message.walk():

            type = part.get_content_type()
            disposition = str(part.get("Content-Disposition"))

            if type == "text/html" and "attachment" not in disposition:
                payload = part.get_payload(decode=True)
                html_body = payload.decode("utf-8", errors="replace")
            
            if type == "text/plain" and "attachment" not in disposition:
                payload = part.get_payload(decode=True)
                mail_body = payload.decode("utf-8", errors="replace")

    else:
        payload = message.get_payload(decode=True)
        if message.get_content_type() == "text/html":
            html_body = payload.decode("utf-8", errors="replace")
        else:
            mail_body = payload.decode("utf-8", errors="replace")


    if mail_body:
        body = mail_body
    
    elif html_body:
        html = html2text.HTML2Text()
        html.ignore_links = False
        html.body_width = 0

        body = html.handle(html_body).strip()
    
    else:
        body = ""

    email_data = {
        "id": email_id,
        "message_id": message["Message-ID"],
        "references": message["References"],
        "subject": clean_mail(message["Subject"] or ""),
        "from": clean_mail(message["From"]),
        "to": clean_mail(message["To"]),
        "date": message["Date"],
        "body": body,
        "html_body": html_body,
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
        result, data = connection.fetch(id, "(FLAGS BODY.PEEK[HEADER.FIELDS (FROM TO SUBJECT DATE)])")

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
            "to": clean_mail(message["To"]),
            "subject": clean_mail(message["Subject"] or ""),
            "date": message["Date"],
            "flags": header_flags.decode()
        })

    return emails


def star_email(connection, email_id, label="INBOX"):
    if " " in label:
        without_spaces = f'"{label}"'
    else:
        without_spaces = label

    connection.select(without_spaces)
    connection.store(email_id, "+FLAGS", "\\Flagged")

def unstar_email(connection, email_id, label="INBOX"):
    if " " in label:
        without_spaces = f'"{label}"'
    else:
        without_spaces = label

    connection.select(without_spaces)
    connection.store(email_id, "-FLAGS", "\\Flagged")


def mark_unread(connection, email_id, label="INBOX"):
    if " " in label:
        without_spaces = f'"{label}"'
    else:
        without_spaces = label

    connection.select(without_spaces)
    connection.store(email_id, "-FLAGS", "\\Seen")


def delete_email(connection, email_id, label="INBOX", trash_label="trash"):
    if " " in label:
        without_spaces = f'"{label}"'
    else:
        without_spaces = label

    connection.select(without_spaces)
    connection.copy(email_id, trash_label)
    connection.store(email_id, "+FLAGS", "\\Deleted")
    connection.expunge()


def archive_email(connection, email_id, label="INBOX", all_label=""): #! don't work for some reason...
    if " " in label:
        without_spaces = f'"{label}"'
    else:
        without_spaces = label

    connection.select(without_spaces)
    connection.copy(email_id, all_label)
    connection.store(email_id, "+FLAGS", "\\Deleted")
    connection.expunge()


def open_in_browser(email_data):
    subject = email_data["subject"] or "No Subject"
    mail_plain_body = email_data["body"] or ""
    mail_html_body = email_data["html_body"] or ""

    if mail_html_body:
        content = mail_html_body
    else:
        content = f"<pre style='white-space: pre-wrap;'>{mail_plain_body}</pre>"
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">

    <style>
        body {{
            font-family: Arial, sans-serif;
            background-color: #ffffff;
            margin: 0;
            padding: 0;
        }}

        .container {{
            max-width: 800px;
            margin: auto;
            padding: 20px:
        }}

        .email-header {{
            margin-bottom: 20px;
        }}

        .email-header p {{
            margin: 5px 0;
        }}

    </style>
</head>

<body>
    <div class="container">
        <div class="email-header">
            <p><strong>From:</strong> {email_data["from"]}</p>
            <p><strong>To:</strong> {email_data["to"]}</p>
            <p><strong>Date:</strong> {email_data["date"]}</p>
            <h3><strong>{subject}</strong></h3>
        </div>

        {content}

    </div)>
    
</body>
</html>"""

    file = tempfile.NamedTemporaryFile(delete=False, suffix=".html", mode="w", encoding="utf-8")
    file.write(html)
    file.close()

    webbrowser.open(f"file://{file.name}")
