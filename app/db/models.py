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

from sqlalchemy.orm import relationship, backref
from datetime import datetime
from sqlalchemy import UniqueConstraint, func
from app.db.base import Base
from app.enums import IncidentType, LocationType


class State(Base):
    __tablename__ = "states"
 
    id   = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    zone = Column(String)  # e.g. North Central, South West
 
    lgas = relationship("LGA", back_populates="state")
 
 
class LGA(Base):
    __tablename__ = "lgas"
 
    id        = Column(Integer, primary_key=True)
    name      = Column(String, nullable=False)
    state_id  = Column(Integer, ForeignKey("states.id"), nullable=False)
    latitude  = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
 
    state     = relationship("State", back_populates="lgas")
    locations = relationship("LocationLGA", back_populates="lga")
 
 
class Location(Base):
    """
    Any searchable geographic entity — town, village, road, highway, corridor.
    A corridor like Lokoja-Okene Road links to multiple LGAs via LocationLGA.
    A simple village typically links to just one LGA.
    """
    __tablename__ = "locations"
 
    id                 = Column(Integer, primary_key=True)
    name               = Column(String, nullable=False, index=True)
    type               = Column(Enum(LocationType), nullable=True)
    parent_location_id = Column(Integer, ForeignKey("locations.id"), nullable=True)
    latitude           = Column(Float, nullable=True)
    longitude          = Column(Float, nullable=True)
 
    # Self-referential: a junction can belong to a road, a road to a corridor
    children  = relationship(
        "Location",
        backref=backref("parent", remote_side="Location.id")
    )
 
    lgas      = relationship("LocationLGA", back_populates="location", cascade="all, delete-orphan")
    aliases   = relationship("LocationAlias", back_populates="location", cascade="all, delete-orphan")
    incidents = relationship("IncidentLocation", back_populates="location", cascade="all, delete-orphan")
 
 
class LocationLGA(Base):
    """
    Junction table between Location and LGA.
    Allows one location (e.g. a corridor) to span multiple LGAs.
    """
    __tablename__ = "location_lgas"
 
    id          = Column(Integer, primary_key=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)
    lga_id      = Column(Integer, ForeignKey("lgas.id"), nullable=False)
 
    location = relationship("Location", back_populates="lgas")
    lga      = relationship("LGA", back_populates="locations")
 
    __table_args__ = (
        UniqueConstraint("location_id", "lga_id", name="uq_location_lga"),
    )
 
 
class LocationAlias(Base):
    """
    Alternative names for a location used during NLP matching.
    e.g. 'Ayetoro-Kiri', 'Ayetoro Kiri', 'Kiri' all point to the same Location.
    """
    __tablename__ = "location_aliases"
 
    id          = Column(Integer, primary_key=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)
    alias       = Column(String, nullable=False, index=True)
 
    location = relationship("Location", back_populates="aliases")
 
    __table_args__ = (
        UniqueConstraint("location_id", "alias", name="uq_location_alias"),
    )
 
 
# ─── NEWS SOURCES ─────────────────────────────────────────────────────────────
 
class NewsSource(Base):
    __tablename__ = "news_sources"
 
    id                = Column(Integer, primary_key=True)
    name              = Column(String, unique=True, nullable=False)
    base_url          = Column(String, nullable=False, index=True)
    rss_url           = Column(String, nullable=True, index=True)
    credibility_score = Column(Float, default=0.5)
 
    incidents = relationship("Incident", back_populates="source")
 
 
# ─── INCIDENTS ────────────────────────────────────────────────────────────────
 
class Incident(Base):
    __tablename__ = "incidents"
 
    id            = Column(Integer, primary_key=True)
    title         = Column(String, nullable=False)
    summary       = Column(Text)
    raw_text      = Column(Text)
    article_url   = Column(String, unique=True, nullable=False)
    incident_type = Column(Enum(IncidentType), nullable=True)
    published_at  = Column(DateTime, nullable=True, index=True)
    created_at    = Column(DateTime, server_default=func.now())
 
    source_id = Column(Integer, ForeignKey("news_sources.id"), nullable=True)
    source    = relationship("NewsSource", back_populates="incidents")
    locations = relationship("IncidentLocation", back_populates="incident")
 
 
class IncidentLocation(Base):
    """
    Links an incident to one or more locations.
    confidence_score: how certain the pipeline is about this location tag (0.0 - 1.0)
    is_primary: the most specific/central location for this incident
    """
    __tablename__ = "incident_locations"
 
    id               = Column(Integer, primary_key=True)
    incident_id      = Column(Integer, ForeignKey("incidents.id"), nullable=False)
    location_id      = Column(Integer, ForeignKey("locations.id"), nullable=False)
    confidence_score = Column(Float, default=1.0)
    is_primary       = Column(Boolean, default=False)
 
    incident = relationship("Incident", back_populates="locations")
    location = relationship("Location", back_populates="incidents")
 
    __table_args__ = (
        UniqueConstraint("incident_id", "location_id", name="uq_incident_location"),
    )
