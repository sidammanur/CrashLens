"""Texas Peace Officer's Crash Report (CR-3): the code lists the evidence form uses, and how they map to our rules.

Code lists copied from TxDOT, "Texas Peace Officer's Crash Report - Code Sheet", Form CR-3CS 4/1/2023,
https://ftp.txdot.gov/pub/txdot-info/trf/crash_notifications/2023/code-sheet.pdf (retrieved 2026-12-10): item 38
"Factors and Conditions", 40 "Weather Condition", 41 "Light Condition", 45 "Surface Condition". Field names follow
TxDOT, "Instructions to Police for Reporting Crashes" (CR-100, Version 29.0, 6/4/2025): 3.3 Vehicle, Driver & Persons
(UNIT NUM., LP NUM., VEH. YEAR/MAKE/MODEL/COLOR, DL/ID NUM., DOB, ADDRESS, NAME), 4.3 Charges (UNIT NUM., CHARGE,
CITATION/REFERENCE NUM.), 4.6.1 Contributing Factors (Investigator's Opinion: CONTRIBUTING, MAY HAVE CNTRB.), 4.6.3
Environmental and Roadway Conditions, 4.7 Narrative and Diagram (INVESTIGATORS NARRATIVE OPINION OF WHAT HAPPENED,
FIELD DIAGRAM - NOT TO SCALE).

FACTOR_RULE and STATUTE_RULE are this project's mapping (not TxDOT's): a code or a cited statute maps to a rule
only when its text names the same duty the rule encodes; every other code is shown but changes nothing.
"""

FACTORS: dict[int, str] = {
    1: "Animal on Road - Domestic",
    2: "Animal on Road - Wild",
    3: "Backed without Safety",
    4: "Changed Lane when Unsafe",
    14: "Disabled in Traffic Lane",
    15: "Disregard Stop and Go Signal",
    16: "Disregard Stop Sign or Light",
    17: "Disregard Turn Marks at Intersection",
    18: "Disregard Warning Sign at Construction",
    19: "Distraction in Vehicle",
    20: "Driver Inattention",
    21: "Drove Without Headlights",
    22: "Failed to Control Speed",
    23: "Failed to Drive in Single Lane",
    24: "Failed to Give Half of Roadway",
    25: "Failed to Heed Warning Sign or Traffic Control Device",
    26: "Failed to Pass to Left Safely",
    27: "Failed to Pass to Right Safely",
    28: "Failed to Signal or Gave Wrong Signal",
    29: "Failed to Stop at Proper Place",
    30: "Failed to Stop for School Bus",
    31: "Failed to Stop for Train",
    32: "Failed to Yield ROW - Emergency Vehicle",
    33: "Failed to Yield ROW - Open Intersection",
    34: "Failed to Yield ROW - Private Drive",
    35: "Failed to Yield ROW - Stop Sign",
    36: "Failed to Yield ROW - To Pedestrian",
    37: "Failed to Yield ROW - Turning Left",
    38: "Failed to Yield ROW - Turn on Red",
    39: "Failed to Yield ROW - Yield Sign",
    40: "Fatigued or Asleep",
    41: "Faulty Evasive Action",
    42: "Fire in Vehicle",
    43: "Fleeing or Evading Police",
    44: "Followed Too Closely",
    45: "Had Been Drinking",
    46: "Handicapped Driver (Explain in Narrative)",
    47: "Ill (Explain in Narrative)",
    48: "Impaired Visibility (Explain in Narrative)",
    49: "Improper Start from a Stopped, Standing, or Parked Position",
    50: "Load Not Secured",
    51: "Opened Door Into Traffic Lane",
    52: "Oversized Vehicle or Load",
    53: "Overtake and Pass Insufficient Clearance",
    54: "Parked and Failed to Set Brakes",
    55: "Parked in Traffic Lane",
    56: "Parked without Lights",
    57: "Passed in No Passing Lane",
    58: "Passed on Shoulder",
    59: "Pedestrian FTYROW to Vehicle",
    60: "Unsafe Speed",
    61: "Speeding - (Over Limit)",
    62: "Taking Medication (Explain in Narrative)",
    63: "Turned Improperly - Cut Corner on Left",
    64: "Turned Improperly - Wide Right",
    65: "Turned Improperly - Wrong Lane",
    66: "Turned when Unsafe",
    67: "Intoxicated - Alcohol",
    68: "Intoxicated - Drug",
    69: "Wrong Side - Approach or Intersection",
    70: "Wrong Side - Not Passing",
    71: "Wrong Way - One Way Road",
    73: "Road Rage",
    74: "Cell/Mobile Device Use - Talking",
    75: "Cell/Mobile Device Use - Texting",
    76: "Cell/Mobile Device Use - Other",
    77: "Cell/Mobile Device Use - Unknown",
    78: "Failed to slow or move over for vehicles displaying emergency lights",
    79: "Drove on improved shoulder",
    98: "Other (Explain in Narrative)",
}

WEATHER: dict[int, str] = {
    1: "Clear",
    2: "Cloudy",
    3: "Rain",
    4: "Sleet/Hail",
    5: "Snow",
    6: "Fog",
    7: "Blowing Sand/Snow",
    8: "Severe Crosswinds",
    98: "Other (Explain in Narrative)",
    99: "Unknown",
}

LIGHT: dict[int, str] = {
    1: "Daylight",
    2: "Dark, Not Lighted",
    3: "Dark, Lighted",
    4: "Dark, Unknown Lighting",
    5: "Dawn",
    6: "Dusk",
    98: "Other (Explain in Narrative)",
    99: "Unknown",
}

SURFACE: dict[int, str] = {
    1: "Dry",
    2: "Wet",
    3: "Standing Water",
    4: "Snow",
    5: "Slush",
    6: "Ice",
    7: "Sand, Mud, Dirt",
    98: "Other (Explain in Narrative)",
    99: "Unknown",
}

# Contributing-factor code -> the rule (rules.yaml) whose duty it names.
FACTOR_RULE: dict[int, str] = {
    4: "unsafe_lane_change",  # Changed Lane when Unsafe
    15: "red_light",  # Disregard Stop and Go Signal
    16: "stop_sign",  # Disregard Stop Sign or Light
    22: "unsafe_speed",  # Failed to Control Speed
    23: "unsafe_lane_change",  # Failed to Drive in Single Lane
    24: "left_of_center",  # Failed to Give Half of Roadway
    35: "stop_sign",  # Failed to Yield ROW - Stop Sign
    37: "left_turn_yield",  # Failed to Yield ROW - Turning Left
    44: "follow_too_close",  # Followed Too Closely
    60: "unsafe_speed",  # Unsafe Speed
    61: "unsafe_speed",  # Speeding - (Over Limit)
    69: "left_of_center",  # Wrong Side - Approach or Intersection
    70: "left_of_center",  # Wrong Side - Not Passing
}

# A cited statute (Tex. Transp. Code section in the CHARGE text) -> the rule encoding it.
STATUTE_RULE: dict[str, str] = {
    "544.007": "red_light",
    "545.153": "stop_sign",
    "544.010": "stop_sign",
    "545.152": "left_turn_yield",
    "545.062": "follow_too_close",
    "545.051": "left_of_center",
    "545.060": "unsafe_lane_change",
    "545.351": "unsafe_speed",
    "545.352": "unsafe_speed",
}

# Surface condition code -> the friction class the stopping-distance fact uses (facts.MU has only dry and wet).
# Snow, slush, ice and sand/mud are slipperier than wet; with no lower class they use wet, which over-estimates
# their friction (stopping distances come out short). 98/99 (other/unknown): no friction class.
SURFACE_FRICTION: dict[int, str] = {1: "dry", 2: "wet", 3: "wet", 4: "wet", 5: "wet", 6: "wet", 7: "wet"}
