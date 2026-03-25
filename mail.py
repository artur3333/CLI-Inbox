import os
import imaplib
import smtplib
import email
import html2text
import webbrowser
import tempfile
import re
import time
from email import encoders

from email.header import decode_header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email.utils import formatdate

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

    result = " ".join(result.split())

    return result


def get_local_date(date):
    datee = email.utils.parsedate_to_datetime(date)
    local_date = datee.astimezone().strftime("%Y-%m-%d %H:%M:%S")

    return local_date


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


def get_total_pages(connection, label="INBOX", emails_per_page=20):
    if " " in label:
        without_spaces = f'"{label}"'
    else:
        without_spaces = label

    connection.select(without_spaces)
    result, data = connection.search(None, "ALL")

    ids = data[0].split()
    total_emails = len(ids)

    total_pages = (total_emails + emails_per_page - 1) // emails_per_page

    return max(total_pages, 1)


def get_inbox(connection, label="INBOX", page=1, emails_per_page=20):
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
    
    total_pages = get_total_pages(connection, label, emails_per_page)
    ids = data[0].split()
    ids.reverse()

    page = max(1, min(page, total_pages))

    page_ids = ids[(page - 1) * emails_per_page:(page - 1) * emails_per_page + emails_per_page]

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
    
    result, data = connection.fetch(email_id, "(BODY.PEEK[])")

    if result != "OK":
        return None
    
    if not data or not data[0] or not data[0][1]:
        return None
    
    header_data = data[0][1]
    message = email.message_from_bytes(header_data)

    mail_body = ""
    html_body = ""
    attachments = []

    if message.is_multipart():
        for part in message.walk():

            type = part.get_content_type()
            disposition = str(part.get("Content-Disposition"))

            if type == "text/html" and "attachment" not in disposition:
                payload = part.get_payload(decode=True)
                html_body = payload.decode("utf-8", errors="replace")
            
            if type == "text/plain" and "attachment" not in disposition:
                payload = part.get_payload(decode=True)
                mail_body = payload.decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")

            elif "attachment" in disposition:
                filename = part.get_filename()
                payload = part.get_payload(decode=True)
                attachments.append({"filename": clean_mail(filename), "content_type": type, "size": len(payload), "part": payload})

    else:
        payload = message.get_payload(decode=True)
        if message.get_content_type() == "text/html":
            html_body = payload.decode("utf-8", errors="replace")
        else:
            mail_body = payload.decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")


    if mail_body:
        body = mail_body
    
    elif html_body:
        html = html2text.HTML2Text()
        html.ignore_links = False
        html.body_width = 0

        body = html.handle(html_body).strip()
    
    else:
        body = ""


    if isinstance(email_id, bytes):
        email_id = email_id.decode()
    else:
        email_id = str(email_id)

    email_data = {
        "id": email_id,
        "label": label,
        "message_id": message["Message-ID"],
        "references": message["References"],
        "subject": clean_mail(message["Subject"] or ""),
        "from": clean_mail(message["From"]),
        "to": clean_mail(message["To"]),
        "date": get_local_date(message["Date"]),
        "body": body,
        "html_body": html_body,
        "attachments": attachments,
        "cc": clean_mail(message["Cc"] or ""),
        "bcc": clean_mail(message["Bcc"] or "")
    }

    return email_data


def get_thread(connection, email_id, label="INBOX", all_labels=""):
    if " " in label:
        without_spaces = f'"{label}"'
    else:
        without_spaces = label

    connection.select(without_spaces)
    
    result, data = connection.fetch(email_id, "(X-GM-THRID)")
    if result != "OK" or not data or data[0] is None or data[0][0] is None:
        return []
    
    if isinstance(data[0], tuple):
        raw = data[0][0].decode()
    else:
        raw = data[0].decode()

    match = re.search(r"X-GM-THRID\s+(\d+)", raw)
    if not match:
        return []
    
    thread_id = match.group(1)

    if " " in all_labels:
        all_without_spaces = f'"{all_labels}"'
    else:
        all_without_spaces = all_labels
    
    connection.select(all_without_spaces)

    result, data = connection.search(None, f"X-GM-THRID {thread_id}")
    if result != "OK" or not data or data[0] is None:
        return []
    
    ids = data[0].split()
    if not ids:
        return []
    
    thread_emails_data = []
    for id in ids:
        email_data = get_email(connection, id, all_labels)
        if email_data:
            thread_emails_data.append(email_data)
        
    return thread_emails_data


def download_attachment(email_data, attachment_number, folder, label="INBOX"):
    attachments = email_data["attachments"] or []
    
    if not attachments:
        print_error("No attachments found for this email.")
        return False
    
    if attachment_number < 0 or attachment_number >= len(attachments):
        print_error("Invalid attachment number")
        return False
    
    attachment_data = attachments[attachment_number]
    name = attachment_data["filename"]
    content = attachment_data["part"]

    path = os.path.join(folder, name)
    if os.path.exists(path):
        print_error("File already exists")
        return False
    
    os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as file:
        file.write(content)

    return path


def send_email(connection, to, subject, body, reply_to=None, parents="", attachments=None, cc=None, bcc=None):
    try:
        message = MIMEMultipart()
        message["From"] = connection.user
        message["To"] = to
        message["Subject"] = subject
        message["Date"] = formatdate(localtime=True)

        if cc:
            message["Cc"] = cc

        if reply_to:
            if not reply_to.startswith("<") and not reply_to.endswith(">"):
                reply_to = f"<{reply_to}>"

            message["In-Reply-To"] = reply_to

            full_references = f"{parents or ''} {reply_to}".strip()
            message["References"] = full_references

        message.attach(MIMEText(body, "plain"))

        for path in (attachments or []):
            filename = os.path.basename(path)
            with open(path, "rb") as file:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(file.read())
                encoders.encode_base64(part)
                part.add_header("Content-Disposition", f'attachment; filename="{filename}"')
                message.attach(part)

        to_cc_bcc = []
        for thing in [to, cc, bcc]:
            if not thing:
                continue

            for address in thing.split(","):
                address = address.strip()
                to_cc_bcc.append(address)

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(connection.user, connection.password)
            server.sendmail(connection.user, to_cc_bcc, message.as_string())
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


def create_label(connection, name):
    if " " in name:
        name = f'"{name}"'
    else:
        name = name

    connection.create(name)


def delete_label(connection, name):
    if " " in name:
        name = f'"{name}"'
    else:
        name = name

    connection.delete(name)


def rename_label(connection, old_name, new_name):
    if " " in old_name:
        old_name = f'"{old_name}"'
    else:
        old_name = old_name

    if " " in new_name:
        new_name = f'"{new_name}"'
    else:
        new_name = new_name

    connection.rename(old_name, new_name)


def set_label(connection, email_id, name, label="INBOX"):
    if " " in label:
        without_spaces = f'"{label}"'
    else:
        without_spaces = label

    if " " in name:
        name = f'"{name}"'
    else:
        name = name

    connection.select(without_spaces)
    connection.copy(email_id, name)


def unset_label(connection, email_id, name, label="INBOX"):
    if " " in label:
        without_spaces = f'"{label}"'
    else:
        without_spaces = label

    if " " in name:
        formatted_name = f'"{name}"'
    else:
        formatted_name = name

    if label == name:
        connection.select(without_spaces)

        message_id = None
        result, data = connection.fetch(email_id, "(X-GM-MSGID)")
        if result == "OK" and data is not None:
            for item in data:
                if isinstance(item, tuple) and item[0] is not None:
                    if item[0] is not None:
                        raw = item[0].decode()
                    else:
                        raw = ""

                elif isinstance(item, bytes):
                    raw = item.decode()

                else:
                    raw = ""

                match = re.search(r"X-GM-MSGID\s+(\d+)", raw)
                if match:
                    message_id = match.group(1)
                    break
        
        if message_id:
            connection.select("INBOX")
            result, data = connection.search(None, f"X-GM-MSGID {message_id}")
            if result == "OK" and data is not None:
                ids = data[0].split()
                if ids:
                    connection.store(ids[0], "-X-GM-LABELS", formatted_name)
                    connection.expunge()
                    return

    connection.select(without_spaces)
    connection.store(email_id, "-X-GM-LABELS", formatted_name)
    connection.expunge()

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


def archive_email(connection, email_id, label="INBOX", all_label=""):
    if " " in label:
        without_spaces = f'"{label}"'
    else:
        without_spaces = label

    connection.select(without_spaces)
    connection.store(email_id, "+FLAGS", "\\Deleted")
    connection.expunge()


def save_draft(connection, to, subject, body, cc=None, bcc=None, draft_label="[Gmail]/Drafts"):
    message = MIMEText(body or "", "plain")
    message["From"] = connection.user
    message["To"] = to or ""
    message["Subject"] = subject or ""
    message["Date"] = formatdate(localtime=True)
    if cc:
        message["Cc"] = cc
    if bcc:
        message["Bcc"] = bcc


    draft_message = message.as_bytes()

    connection.append(draft_label, "\\Draft", imaplib.Time2Internaldate(time.time()), draft_message)


def delete_draft(connection, email_id, draft_label="[Gmail]/Drafts"):
    if " " in draft_label:
        without_spaces = f'"{draft_label}"'
    else:
        without_spaces = draft_label

    connection.select(without_spaces)
    connection.store(email_id, "+FLAGS", "\\Deleted")
    connection.expunge()


def untrash_email(connection, email_id, trash_label="trash", inbox_label="INBOX", all_label=""):
    if " " in trash_label:
        without_spaces = f'"{trash_label}"'
    else:
        without_spaces = trash_label

    result, _ = connection.select(without_spaces)
    if result != "OK":
        return False

    result, data = connection.search(None, str(email_id))
    if result != "OK" or not data or not data[0]:
        return False

    result, _ = connection.copy(email_id, inbox_label)
    if result != "OK":
        return False
    
    connection.store(email_id, "+FLAGS", "\\Deleted")
    connection.expunge()
    return True


def open_in_browser(email_data):
    if isinstance(email_data, dict):
        email_data = [email_data]
    
    subject_of_thread = " ".join(email_data[0]["subject"].splitlines()).strip()
    emails_html = ""
    for item, data in enumerate(email_data, 1):
        subject = data["subject"] or "No Subject"
        mail_plain_body = data["body"] or ""
        mail_html_body = data["html_body"] or ""

        if mail_html_body:
            content = mail_html_body
        else:
            content = f"<pre style='white-space: pre-wrap;'>{mail_plain_body}</pre>"

        last = item == len(email_data)
        if last:
            card = "email-card-last"
        else:
            card = "email-card"

        emails_html += f"""
        <div class="{card}">
            <div class="email-header">
                <p><strong>From:</strong> {data["from"]}</p>
                <p><strong>To:</strong> {data["to"]}</p>
                <p><strong>Date:</strong> {data["date"]}</p>
                <h3><strong>{subject}</strong></h3>
            </div>
            {content}
        </div>
"""

    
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
        }}

        .email-header {{
            margin-bottom: 20px;
            font-size: 1rem;
            color: #555;
        }}

        .email-header p {{
            margin: 3px 0;
            font-size: 0.9rem;
            color: #777;
        }}

        .email-card {{
            background: #ffffff;
            border: 1px solid #ddd;
            border-radius: 5px;
            margin-bottom: 10px;
            padding: 16px 20px;
        }}

        .email-card-last {{
            background: #ffffff;
            border: 1px solid #4285f4;
            border-radius: 5px;
            margin-bottom: 10px;
            padding: 16px 20px;
        }}

        .email-body {{
            white-space: pre-wrap;
        }}

    </style>
</head>

<body>
    <div class="container">
        <h2>{subject_of_thread}</h2>
        {emails_html}
    </div>
    
</body>
</html>"""

    file = tempfile.NamedTemporaryFile(delete=False, suffix=".html", mode="w", encoding="utf-8")
    file.write(html)
    file.close()

    webbrowser.open(f"file://{file.name}")
