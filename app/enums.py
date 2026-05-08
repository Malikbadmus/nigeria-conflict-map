from enum import Enum

class IncidentType(str, Enum):
    KIDNAPPING = "kidnapping"
    ARMED_ATTACK = "armed_attack"
    BOMBING = "bombing"
    ROBBERY = "robbery"
    COMMUNAL_CLASH = "communal_clash"
    BANDITRY = "banditry"
    OTHER = "other"
