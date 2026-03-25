from datetime import datetime
import copy
import os
from email.utils import formatdate, parsedate_to_datetime
from datetime import timedelta

import mail
from utils import print_error

demo_adress = "demo@hackclub.com"


def date(days_ago_from_now, hours=0, minutes=0):
    now = datetime.now()
    date = (now - timedelta(days=days_ago_from_now)).replace(hour=hours, minute=minutes, second=0).strftime("%a, %d %b %Y %H:%M:%S +0000")
    return date

EMAILS = [
    {
        "id": "1",
        "from": "Github <noreply@github.com>",
        "to": demo_adress,
        "subject": "New login to your account",
        "date": date(10, 12, 0),
        "flags": "",
        "body": "We noticed a new login to your account bla bla bla, unimportant XD\n\nIf this was you, you can safely ignore this email.\n\nBruhh",
        "html_body": "",
        "attachments": [],
        "message_id": "<gh-12345@git>",
        "references": ""
    },
    {
        "id": "2",
        "from": "Idk Idk <idk@example.idk>",
        "to": demo_adress,
        "subject": "Hello",
        "date": date(7, 18, 30),
        "flags": "",
        "body": "Hello, this is a demo email.\n\nBest regards,\nIdk Idkkkkkkkkkkk",
        "html_body": "",
        "attachments": [],
        "message_id": "<idk-12345@idk>",
        "references": ""
    },
    {
        "id": "3",
        "from": "Spammy <spammy@example.com>",
        "to": demo_adress,
        "subject": "You won a million dollars!!!",
        "date": date(5, 9, 15),
        "flags": "",
        "body": "Congratulations! You've won a million dollars! Click the link below to claim your prize.\n\nhttp://scam.example.com",
        "html_body": "",
        "attachments": [],
        "message_id": "<spammy-12345@spam>",
        "references": ""
    },
    {
        "id": "4",
        "from": "Friend <imoutofideas@example.com>",
        "to": demo_adress,
        "subject": "Check out this cool photo!",
        "date": date(2, 14, 45),
        "flags": "",
        "body": "Hey, I just wanted to share this cool photo with you. Hope you like it!\n\nBest,\nYour Friend",
        "html_body": "",
        "attachments": [{"filename": "photo.jpg", "content_type": "image/jpeg", "size": 1024, "part": b"\xff\xd8\xff\xe0" + b"\x00" * 1020}], # fake thing, it won't open lol
        "message_id": "<friend-12345@friend>",
        "references": ""
    }
]

LABELS = [
    {"name": "INBOX", "display": "INBOX"},
    {"name": "[Gmail]/Sent Mail", "display": "Sent Mail"},
    {"name": "[Gmail]/Drafts", "display": "Drafts"},
    {"name": "[Gmail]/Spam", "display": "Spam"},
    {"name": "[Gmail]/Trash", "display": "Trash"},
    {"name": "[Gmail]/Starred", "display": "Starred"},
    {"name": "[Gmail]/All Mail", "display": "All Mail"}
]

DEFAULT_LABELS = {
    "INBOX": "INBOX",
    "sent": "[Gmail]/Sent Mail",
    "trash": "[Gmail]/Trash",
    "drafts": "[Gmail]/Drafts",
    "spam": "[Gmail]/Spam",
    "all": "[Gmail]/All Mail",
    "starred": "[Gmail]/Starred"
}

store= {
    "INBOX": copy.deepcopy(EMAILS),
    "[Gmail]/Sent Mail": [],
    "[Gmail]/Drafts": [],
    "[Gmail]/Spam": [],
    "[Gmail]/Trash": [],
    "[Gmail]/All Mail": copy.deepcopy(EMAILS),
    "[Gmail]/Starred": []
}

labels = copy.deepcopy(LABELS)

flags = {}
for email in EMAILS:
    if email["flags"]:
        flags[email["id"]] = set(email["flags"].split())
    else:
        flags[email["id"]] = set()


class Connection:
    def __init__(self):
        self.user = "demo@hackclub.com"
        self.password = "demo"


def connect(email, password):
    return Connection()


def disconnect(connection):
    pass


def get_default_labels(connection):
    return DEFAULT_LABELS


def get_total_pages(connection, label="INBOX", emails_per_page=20):
    if label not in store:
        return 0

    total_emails = len(store[label])
    total_pages = (total_emails + emails_per_page - 1) // emails_per_page
    return total_pages


def get_inbox(connection, label="INBOX", page=1, emails_per_page=20):
    all_emails = sorted(store.get(label, []), key=lambda email: parsedate_to_datetime(email["date"]), reverse=True)

    total_pages = get_total_pages(connection, label, emails_per_page)
    page = max(1, min(page, total_pages))

    start = (page - 1) * emails_per_page
    end = start + emails_per_page

    result =  []
    for email in all_emails[start:end]:
        result.append({
            "id": email["id"],
            "from": email["from"],
            "to": email["to"],
            "subject": email["subject"],
            "date": email["date"],
            "flags": " ".join(flags[email["id"]]),
            "label": label
        })
    
    return result


def get_email(connection, email_id, label="INBOX"):
    target = None
    for email in store.get(label, []):
        if email["id"] == email_id:
            target = email
            break
    
    if target is None:
        return None
    
    return {
        "id": target["id"],
        "label": label,
        "message_id": target["message_id"],
        "references": target["references"],
        "subject": target["subject"],
        "from": target["from"],
        "to": target["to"],
        "cc": target.get("cc", ""),
        "bcc": target.get("bcc", ""),
        "date": target["date"],
        "body": target["body"],
        "html_body": target["html_body"],
        "attachments": target["attachments"],
        "flags": " ".join(flags[target["id"]])
    }


def get_thread(connection, email_id, label="INBOX", all_labels=""):
    email_data = get_email(connection, email_id, label)
    if not email_data:
        return []
    
    thread_ids = set()
    thread_ids.add(email_data["message_id"])

    if email_data["references"]:
        for reference in email_data["references"].split():
            thread_ids.add(reference)

    seen = set()
    thread_emails_data = []
    for label, value in store.items():
        for item in value:
            message_id = item["message_id"]
            references = item["references"]

            in_ids = message_id in thread_ids
            references_overlap = False
            for reference in references.split():
                if reference in thread_ids:
                    references_overlap = True
                    break

            if in_ids or references_overlap:
                if message_id in seen:
                    continue

                seen.add(message_id)

                data = get_email(connection, item["id"], label)
                if data:
                    thread_emails_data.append(data)

    thread_emails_data.sort(key=lambda email_data: email_data["date"])
    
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
    new_id = str(1000 + len(store.get("[Gmail]/Sent Mail", []) or []))

    formatted_attachments = []
    for path in (attachments or []):
        name = os.path.basename(path)
        with open(path, "rb") as file:
            content = file.read()

        formatted_attachments.append({"filename": name, "content_type": "application/octet-stream", "size": len(content), "part": content})

    sent_email = {
        "id": new_id,
        "from": demo_adress,
        "to": to,
        "cc": cc or "",
        "bcc": bcc or "",
        "subject": subject,
        "date": formatdate(localtime=True),
        "flags": "\\Seen",
        "body": body,
        "html_body": "",
        "attachments": formatted_attachments,
        "message_id": f"<demo-{new_id}@demo>",
        "references": f"{parents or ''} {reply_to or ''}".strip()
    }

    store.setdefault("[Gmail]/Sent Mail", []).append(sent_email)
    flags[new_id] = set(["\\Seen"])

    to_list = []
    for recipient in [to, cc, bcc]:
        if recipient:
            for item in recipient.split(","):
                to_list.append(item.strip())

    if demo_adress in to_list:
        received_id = str(1000 + len(store.get("INBOX", []) or []))
        received_email = dict(sent_email)
        received_email["id"] = received_id
        store["INBOX"].append(received_email)
        store["[Gmail]/All Mail"].append(received_email)
        flags[received_id] = set()
        
    return True


def get_labels(connection):
    return labels


def create_label(connection, name):
    labels.append({"name": name, "display": name})
    store[name] = []


def delete_label(connection, name):
    store.pop(name, None)
    for item, label in enumerate(labels):
        if label["name"] == name:
            labels.pop(item)
            return


def rename_label(connection, old_name, new_name):
    store[new_name] = store.pop(old_name, [])
    for label in labels:
        if label["name"] == old_name:
            label["name"] = new_name
            label["display"] = new_name
            return


def set_label(connection, email_id, name, label="INBOX"):
    for email in store.get(label, []):
        if email["id"] == email_id:
            store.setdefault(name, []).append(email)
            return


def unset_label(connection, email_id, name, label="INBOX"):
    filter = []
    for email in store.get(name, []):
        if email["id"] != email_id:
            filter.append(email)

    store[name] = filter

    
def mark_as_read(connection, email_id, label="INBOX"):
    flags.setdefault(email_id, set()).add("\\Seen")


def search_emails(connection, query, label="INBOX"):
    result = []
    for email in store.get(label, []):
        in_subject = query.lower() in email["subject"].lower()
        in_from = query.lower() in email["from"].lower()
        in_body = query.lower() in email["body"].lower()
        if in_subject or in_from or in_body:
            result.append({
                "id": email["id"],
                "from": email["from"],
                "to": email["to"],
                "subject": email["subject"],
                "date": email["date"],
                "flags": " ".join(flags[email["id"]]),
            })

    return result


def star_email(connection, email_id, label="INBOX"):
    flags.setdefault(email_id, set()).add("\\Flagged")
    
    already_starred = False
    for email in store.get("[Gmail]/Starred", []):
        if email["id"] == email_id:
            already_starred = True
            break

    if not already_starred:
        for email in store.values():
            for item in email:
                if item["id"] == email_id:
                    store.setdefault("[Gmail]/Starred", []).append(item)
                    return


def unstar_email(connection, email_id, label="INBOX"):
    flags.setdefault(email_id, set()).discard("\\Flagged")

    starred = []
    for email in store.get("[Gmail]/Starred", []):
        if email["id"] != email_id:
            starred.append(email)
        
    store["[Gmail]/Starred"] = starred


def mark_unread(connection, email_id, label="INBOX"):
    flags.setdefault(email_id, set()).discard("\\Seen")


def delete_email(connection, email_id, label="INBOX", trash_label="trash", all_label="[Gmail]/All Mail"):
    for item, email in enumerate(store.get(label, [])):
        if email["id"] == email_id:
            removed = store.get(label, []).pop(item)
            store.setdefault(trash_label, []).append(removed)
            
            all_mail = []
            for email in store.get(all_label, []):
                if email["id"] != email_id:
                    all_mail.append(email)

            store[all_label] = all_mail
            return
        
def untrash_email(connection, email_id, trash_label="[Gmail]/Trash", inbox_label="INBOX", all_label="[Gmail]/All Mail"):
    for item, email in enumerate(store.get(trash_label, [])):
        if email["id"] == email_id:
            removed = store.get(trash_label, []).pop(item)
            store.setdefault(inbox_label, []).append(removed)
            
            already_in_all = False
            for email in store.get(all_label, []):
                if email["id"] == email_id:
                    already_in_all = True
                    break

            if not already_in_all:
                store.setdefault(all_label, []).append(removed)

            return True
        
    return False


def archive_email(connection, email_id, label="INBOX", all_label=""):
    for item, email in enumerate(store.get(label, [])):
        if email["id"] == email_id:
            store.get(label, []).pop(item)
            return
        

def save_draft(connection, to, subject, body, cc=None, bcc=None, draft_label="[Gmail]/Drafts"):
    new_id = str(2000 + len(store.get(draft_label, []) or []))
    draft_message = {
        "id": new_id,
        "from": demo_adress,
        "to": to or "",
        "cc": cc or "",
        "bcc": bcc or "",
        "subject": subject or "",
        "date": formatdate(localtime=True),
        "flags": "\\Draft \\Seen",
        "body": body or "",
        "html_body": "",
        "attachments": [],
        "message_id": f"<draft-{new_id}@demo>",
        "references": ""
    }

    store.setdefault(draft_label, []).append(draft_message)
    flags[new_id] = set(["\\Draft", "\\Seen"])


def delete_draft(connection, email_id, draft_label="[Gmail]/Drafts"):
    for item, email in enumerate(store.get(draft_label, [])):
        if email["id"] == email_id:
            store.get(draft_label, []).pop(item)
            return



mail.connect = connect
mail.disconnect = disconnect
mail.get_labels = get_labels
mail.get_default_labels = get_default_labels
mail.get_total_pages = get_total_pages
mail.get_inbox = get_inbox
mail.get_email = get_email
mail.get_thread = get_thread
mail.mark_as_read = mark_as_read
mail.mark_unread = mark_unread
mail.star_email = star_email
mail.unstar_email = unstar_email
mail.delete_email = delete_email
mail.archive_email = archive_email
mail.set_label = set_label
mail.unset_label = unset_label
mail.create_label = create_label
mail.delete_label = delete_label
mail.rename_label = rename_label
mail.search_emails = search_emails
mail.download_attachment = download_attachment
mail.send_email = send_email
mail.save_draft = save_draft
mail.delete_draft = delete_draft
mail.untrash_email = untrash_email
