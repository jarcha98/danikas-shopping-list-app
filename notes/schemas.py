from pydantic import BaseModel


class NoteCreateRequest(BaseModel):
    title: str
    content: str


class NoteUpdateRequest(BaseModel):
    title: str
    content: str