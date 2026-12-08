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


class WeatherCols(Enum):
    SiteID = "SiteID"
    Date = "WeatherDate"
    PrecipMM = "PrecipitationMM"
    WindMax = "WindMaxKmh"

