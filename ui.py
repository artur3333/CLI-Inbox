import email.utils
from datetime import datetime

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from utils import format_date

console = Console()


def truncate(text, max_length):
    if len(text) <= max_length:
        return text
    
    return text[:max_length - 3] + "..."


def print_inbox(emails):
    table = Table(show_header=True, header_style="bold cyan", expand=True, padding=(0, 1))

    table.add_column("ID", style="dim", width=4, justify="right")
    table.add_column("From", min_width=20, max_width=25)
    table.add_column("Subject", min_width=30, max_width=50)
    table.add_column("Date", width=7, justify="right", style="dim")

    for mail in emails:
        from_header = mail["from"]
        if "<" in from_header:
            from_header = from_header.split("<")[0].strip().strip('"')
        
        from_header = truncate(from_header, 23)

        subject_header = mail["subject"] or ""
        subject_header = truncate(subject_header, 60)

        date_header = format_date(mail["date"])

        table.add_row(mail["id"], from_header, subject_header, date_header)

    console.print(Panel(table, title="Inbox", border_style="red"))


def print_email(mail):
    from_header = f"From: {mail['from']}\n"
    to_header = f"To: {mail['to']}\n"
    date_header = f"Date: {mail['date']}\n"
    subject_header = f"Subject: {mail['subject']}"

    console.print(Panel(from_header + to_header + date_header + subject_header, border_style="cyan"))

    mail_body = mail["body"]
    if mail_body:
        console.print(Panel(mail_body, border_style="green"))
    else:
        console.print(Panel("[italic dim]sybau[/]", border_style="green"))

    console.print("\n")
