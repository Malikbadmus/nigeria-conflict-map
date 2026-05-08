from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    Float,
    Boolean,
    Enum
)

from sqlalchemy.orm import relationship
from datetime import datetime
from sqlalchemy import UniqueConstraint, func
from app.db.base import Base
from app.enums import IncidentType

class State(Base):
    __tablename__ = "states"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    zone = Column(String)

    lgas = relationship("LGA", back_populates="state")


class LGA(Base):
    __tablename__ = "lgas"

    id = Column(Integer, primary_key=True)

    state_id = Column(Integer, ForeignKey("states.id"))
    name = Column(String, nullable=False)

    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    state = relationship("State", back_populates="lgas")
    locations = relationship("Location", back_populates="lga")


class Location(Base):
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True)

    name = Column(String, nullable=False)
    type = Column(String)

    lga_id = Column(Integer, ForeignKey("lgas.id"))

    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    aliases = Column(Text)

    lga = relationship("LGA", back_populates="locations")

    incidents = relationship(
        "IncidentLocation",
        back_populates="location"
    )


class LocationAlias(Base):
    __tablename__ = "location_aliases"
    id = Column(Integer, primary_key=True)
    location_id = Column(Integer, ForeignKey("locations.id"))
    alias = Column(String, nullable=False, index=True)
    
    location = relationship("Location", back_populates="aliases")


class NewsSource(Base):
    __tablename__ = "news_sources"

    id = Column(Integer, primary_key=True)

    name = Column(String, unique=True)
    base_url = Column(String)

    rss_url = Column(String, nullable=True)

    credibility_score = Column(Float, default=0.5)


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True)

    title = Column(String, nullable=False)

    summary = Column(Text)

    article_url = Column(String, unique=True)

    raw_text = Column(Text)

    incident_type = Column(Enum(IncidentType), nullable=True)

    published_at = Column(DateTime)

    created_at = Column(DateTime, server_default=func.now())

    source_id = Column(
        Integer,
        ForeignKey("news_sources.id")
    )

    source = relationship("NewsSource")

    locations = relationship(
        "IncidentLocation",
        back_populates="incident"
    )


class IncidentLocation(Base):
    __tablename__ = "incident_locations"

    id = Column(Integer, primary_key=True)

    incident_id = Column(
        Integer,
        ForeignKey("incidents.id")
    )

    location_id = Column(
        Integer,
        ForeignKey("locations.id")
    )

    confidence_score = Column(Float, default=1.0)

    is_primary = Column(Boolean, default=False)

    incident = relationship(
        "Incident",
        back_populates="locations"
    )

    location = relationship(
        "Location",
        back_populates="incidents"
    )
    
    __table_args__ = (
        UniqueConstraint("incident_id", "location_id", name="uq_incident_location"),
    )
