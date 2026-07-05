import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from auth.dependencies import get_current_user_from_cookie
from db.models import User
from db.session import get_db
from notes.schemas import NoteCreateRequest, NoteUpdateRequest
from notes.service import (
    create_note,
    delete_note,
    get_manageable_note,
    get_visible_notes,
    serialize_note,
    update_note,
)
from utils.responses import success_response

logger = logging.getLogger(__name__)

router = APIRouter()


def validate_note_input(title: str, content: str):
    if not title:
        raise HTTPException(status_code=400, detail="Title is required")

    if not content:
        raise HTTPException(status_code=400, detail="Content is required")


@router.get("/notes-cookie")
def get_notes_cookie(
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    logger.info(f"User {current_user.username} fetching notes")

    notes = get_visible_notes(db, current_user)

    return success_response(
        data={
            "notes": [serialize_note(note) for note in notes],
            "count": len(notes),
            "requested_by": current_user.username,
        },
    )


@router.post("/notes-cookie", status_code=201)
def create_note_cookie(
    request: NoteCreateRequest,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    title = request.title.strip()
    content = request.content.strip()

    validate_note_input(title, content)

    note = create_note(db, current_user, title, content)
    logger.info(f"User {current_user.username} created note {note.id}")

    notes = get_visible_notes(db, current_user)

    return success_response(
        data={
            "note": serialize_note(note),
            "notes": [serialize_note(n) for n in notes],
            "count": len(notes),
        },
        message="Note created",
    )


@router.delete("/notes-cookie/{note_id}")
def delete_note_cookie(
    note_id: int,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    logger.info(f"User {current_user.username} attempting to delete note {note_id}")

    note = get_manageable_note(db, note_id, current_user)

    logger.info(f"User {current_user.username} deleting note {note_id}")
    delete_note(db, note)

    notes = get_visible_notes(db, current_user)

    return success_response(
        data={
            "notes": [serialize_note(n) for n in notes],
            "count": len(notes),
        },
        message=f"Note {note_id} deleted",
    )


@router.put("/notes-cookie/{note_id}")
def update_note_cookie(
    note_id: int,
    request: NoteUpdateRequest,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    logger.info(f"User {current_user.username} attempting to update note {note_id}")

    title = request.title.strip()
    content = request.content.strip()

    validate_note_input(title, content)

    note = get_manageable_note(db, note_id, current_user)
    updated_note = update_note(note, db, title, content)

    logger.info(f"User {current_user.username} updated note {note_id}")

    notes = get_visible_notes(db, current_user)

    return success_response(
        data={
            "note": serialize_note(updated_note),
            "notes": [serialize_note(n) for n in notes],
            "count": len(notes),
        },
        message=f"Note {note_id} updated",
    )
