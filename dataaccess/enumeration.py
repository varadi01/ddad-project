from enum import Enum

class CommonCols(Enum):
    """
    common columns between all bos
    """
    RR = "RejectionReason"
    SourceRow = "SourceRow"

class SiteCols(Enum):
    ID = "SiteID"
    NAME = "SiteName"
    CITY = "City"
    LAT = "Latitude"
    LON = "Longitude"
    MAXHRSPERJOB = "MaxHoursPerJob"


class CrewsCols(Enum):
    ID = "CrewID"
    NAME = "CrewName"
    DAILYCAPHRS = "DailyCapacityHours"
    LIFTCERT = "HasLiftCertificate"

class WorkOrderCols(Enum):
    ID = "WorkOrderID"
    SITEID = "SiteID"
    CREWID = "CrewID"
    DATE = "WorkDate"
    PLANNEDHOURS = "PlannedHours"
    OUTDOOR = "Outdoor"
    REQTXT = "RequestText"
    WAH = "work_at_height"
    HM = "hazard_mentioned"
    TT = "task_type"


class WeatherCols(Enum):
    SiteID = "SiteID"
    Date = "WeatherDate"
    PrecipMM = "PrecipitationMM"
    WindMax = "WindMaxKmh"

