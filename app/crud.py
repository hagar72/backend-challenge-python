from datetime import timedelta
from typing import Tuple

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from . import models, schemas


class UnableToBook(Exception):
    pass


def create_booking(db: Session, booking: schemas.BookingBase) -> models.Booking:
    is_possible, reason = is_booking_possible(db=db, booking=booking)
    if not is_possible:
        raise UnableToBook(reason)
    db_booking = models.Booking(
        guest_name=booking.guest_name, unit_id=booking.unit_id,
        check_in_date=booking.check_in_date, number_of_nights=booking.number_of_nights)
    db.add(db_booking)
    db.commit()
    db.refresh(db_booking)
    return db_booking


def is_booking_possible(db: Session, booking: schemas.BookingBase) -> Tuple[bool, str]:
    # check 1 : The Same guest cannot book the same unit multiple times
    if db.execute(
        select(models.Booking).where(
            models.Booking.guest_name == booking.guest_name,
            models.Booking.unit_id == booking.unit_id,
        )
    ).scalars().first():
        return False, 'The given guest name cannot book the same unit multiple times'

    # check 2 : the same guest cannot be in multiple units at the same time
    if db.execute(
        select(models.Booking).where(models.Booking.guest_name == booking.guest_name)
    ).scalars().first():
        return False, 'The same guest cannot be in multiple units at the same time'

    check_out_date = booking.check_in_date + timedelta(days=booking.number_of_nights)

    # check 3 : Unit is available for the check-in date
    if db.execute(
        select(models.Booking).where(
            models.Booking.unit_id == booking.unit_id,

            # Check if the booking request is already booked with in the same booking range
            models.Booking.check_in_date < check_out_date,
            func.date(
                models.Booking.check_in_date,
                func.concat('+', models.Booking.number_of_nights, ' days')
            ) >= booking.check_in_date,
        )
    ).scalars().first():
        return False, 'For the given check-in date, the unit is already occupied'

    return True, 'OK'

def extend_booking(db: Session, booking: schemas.BookingBase) -> models.Booking:
    db_booking = db.execute(
        select(models.Booking).where(
            models.Booking.unit_id == booking.unit_id,
            models.Booking.guest_name == booking.guest_name,
        )
    ).scalars().first()

    if not db_booking:
        return None

    is_possible, reason = is_extention_possible(db=db, booking=booking)
    if not is_possible:
        if not is_possible:
            raise UnableToBook(reason)

    db_booking.check_in_date = booking.check_in_date
    db_booking.number_of_nights = booking.number_of_nights

    db.commit()
    db.refresh(db_booking)
    return db_booking

def is_extention_possible(db: Session, booking: schemas.BookingBase) -> Tuple[bool, str]:
    check_out_date = booking.check_in_date + timedelta(days=booking.number_of_nights)

    # check 3 : Unit is available for the check-in date
    if db.execute(
        select(models.Booking).where(
            models.Booking.guest_name != booking.guest_name,
            models.Booking.unit_id == booking.unit_id,

            # Check if the booking request is already booked with in the same booking range
            models.Booking.check_in_date < check_out_date,
            func.date(
                models.Booking.check_in_date,
                func.concat('+', models.Booking.number_of_nights, ' days')
            ) >= booking.check_in_date,
        )
    ).scalars().first():
        return False, 'Extention isn\'t possible for the given check-in/out date'

    return True, 'OK'