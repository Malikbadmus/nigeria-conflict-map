from enum import Enum

class IncidentType(str, Enum):
    KIDNAPPING = "kidnapping"
    ARMED_ATTACK = "armed_attack"
    BOMBING = "bombing"
    ROBBERY = "robbery"
    COMMUNAL_CLASH = "communal_clash"
    BANDITRY = "banditry"
    OTHER = "other"
    
class LocationType(str, Enum):
    TOWN        = "town"
    VILLAGE     = "village"
    DISTRICT    = "district"
    JUNCTION    = "junction"
    ROAD        = "road"
    HIGHWAY     = "highway"
    CORRIDOR    = "corridor"
    OTHER       = "other"
