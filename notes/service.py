from fastapi import HTTPException
from sqlalchemy.orm import Session

from db.models import Note, User


def serialize_note(note: Note):
    return {
        "id": note.id,
        "title": note.title,
        "content": note.content,
        "created_at": note.created_at.isoformat() if note.created_at else None,
        "owner_id": note.owner_id,
        "owner_username": note.owner.username if note.owner else None,
    }


def get_visible_notes(db: Session, current_user: User):
    query = db.query(Note)

    if current_user.role != "admin":
        query = query.filter(Note.owner_id == current_user.id)

    return query.order_by(Note.id.asc()).all()


def get_manageable_note(db: Session, note_id: int, current_user: User):
    query = db.query(Note).filter(Note.id == note_id)

    if current_user.role != "admin":
        query = query.filter(Note.owner_id == current_user.id)

    note = query.first()

    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    return note


def create_note(db: Session, current_user: User, title: str, content: str):
    note = Note(
        title=title,
        content=content,
        owner_id=current_user.id,
    )

    db.add(note)
    db.commit()
    db.refresh(note)

    return note


def update_note(note: Note, db: Session, title: str, content: str):
    note.title = title
    note.content = content

    db.commit()
    db.refresh(note)

    return note


def delete_note(db: Session, note: Note):
    db.delete(note)
    db.commit()