from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException
from app.database import get_db

from app.models.event import Event
from app.schemas.event import EventCreate, EventResponse, EventUpdate

from app.models.event_participant import EventParticipant
from app.schemas.event_participant import (EventParticipantCreate,EventParticipantResponse,EventParticipantUpdate)

from app.core.security import get_current_user

router = APIRouter(
    prefix="/events",
    tags=["Events"],
    dependencies=[Depends(get_current_user)]
)

@router.post("/", response_model=EventResponse)
def create_event(
    event: EventCreate,
    db: Session = Depends(get_db)
):
    new_event = Event(
        group_id=event.group_id,
        created_by=event.created_by,
        title=event.title,
        description=event.description,
        location=event.location,
        event_date=event.event_date
    )

    db.add(new_event)
    db.commit()
    db.refresh(new_event)

    return new_event

@router.get("/groups/{group_id}", response_model=list[EventResponse])
def get_group_events(
    group_id: int,
    db: Session = Depends(get_db)
):
    events = db.query(Event).filter(
        Event.group_id == group_id
    ).all()

    return events

@router.get("/{event_id}", response_model=EventResponse)
def get_event(
    event_id: int,
    db: Session = Depends(get_db)
):
    event = db.query(Event).filter(
        Event.id == event_id
    ).first()

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    return event

@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    event_data: EventUpdate,
    db: Session = Depends(get_db)
):
    event = db.query(Event).filter(
        Event.id == event_id
    ).first()

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    update_data = event_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(event, key, value)

    db.commit()
    db.refresh(event)

    return event

@router.delete("/{event_id}")
def delete_event(
    event_id: int,
    db: Session = Depends(get_db)
):
    event = db.query(Event).filter(
        Event.id == event_id
    ).first()

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    db.delete(event)
    db.commit()

    return {"message": "Event deleted successfully"}

@router.post(
    "/{event_id}/participants",
    response_model=EventParticipantResponse
)
def join_event(
    event_id: int,
    participant_data: EventParticipantCreate,
    db: Session = Depends(get_db)
):
    event = db.query(Event).filter(
        Event.id == event_id
    ).first()

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    existing = db.query(EventParticipant).filter(
        EventParticipant.event_id == event_id,
        EventParticipant.user_id == participant_data.user_id
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="User already joined this event"
        )

    new_participant = EventParticipant(
        event_id=event_id,
        user_id=participant_data.user_id
    )

    db.add(new_participant)
    db.commit()
    db.refresh(new_participant)

    return new_participant

@router.delete("/{event_id}/participants/{user_id}")
def cancel_participation(
    event_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    participant = db.query(EventParticipant).filter(
        EventParticipant.event_id == event_id,
        EventParticipant.user_id == user_id
    ).first()

    if participant is None:
        raise HTTPException(
            status_code=404,
            detail="Participation not found"
        )

    db.delete(participant)
    db.commit()

    return {"message": "Participation cancelled successfully"}

@router.get("/{event_id}/participants",response_model=list[EventParticipantResponse])
def get_event_participants(
    event_id: int,
    db: Session = Depends(get_db)
):
    event = db.query(Event).filter(
        Event.id == event_id
    ).first()

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    participants = db.query(EventParticipant).filter(
        EventParticipant.event_id == event_id
    ).all()

    return participants

@router.put("/{event_id}/participants/{user_id}")
def update_participation_status(
    event_id: int,
    user_id: int,
    status_data: EventParticipantUpdate,
    db: Session = Depends(get_db)
):
    participant = db.query(EventParticipant).filter(
        EventParticipant.event_id == event_id,
        EventParticipant.user_id == user_id
    ).first()

    if participant is None:
        raise HTTPException(
            status_code=404,
            detail="Participation not found"
        )

    participant.status = status_data.status

    db.commit()
    db.refresh(participant)

    return {
        "message": "RSVP status updated successfully",
        "participant": participant
    }