from src.dataaccess.enumeration import SiteCols, WorkOrderCols, CrewsCols, CommonCols
from pandas import DataFrame
import numpy as np

class DataFrameWrapper:
    def __init__(self, df: DataFrame):
        self.df: DataFrame = df
        self.df["RejectionReason"] = np.empty(df.shape[0], dtype=str)
        self.df[CommonCols.SourceRow.value] = np.asarray(range(2, df.shape[0]+2), dtype=int)

    rejres = property(lambda self: self.df[CommonCols.RR.value])
    sr = property(lambda self: self.df[CommonCols.SourceRow.value])

    def serialize_to_tuples(self):
        return list(self.df.itertuples(index=False, name=None))

class SiteWrapper(DataFrameWrapper):

    def __init__(self, df):
        super().__init__(df)

    id = property(lambda self: self.df[SiteCols.ID.value])
    name = property(lambda self: self.df[SiteCols.NAME.value])
    city = property(lambda self: self.df[SiteCols.CITY.value])
    lat = property(lambda self: self.df[SiteCols.LAT.value])
    lon = property(lambda self: self.df[SiteCols.LON.value])
    maxhr = property(lambda self: self.df[SiteCols.MAXHRSPERJOB.value])

class CrewsWrapper(DataFrameWrapper):
    def __init__(self, df):
        super().__init__(df)

    id = property(lambda self: self.df[CrewsCols.ID.value])
    name = property(lambda self: self.df[CrewsCols.NAME.value])
    dailycap = property(lambda self: self.df[CrewsCols.DAILYCAPHRS.value])
    liftcert = property(lambda self: self.df[CrewsCols.LIFTCERT.value])

class WorkOrderWrapper(DataFrameWrapper):
    def __init__(self, df):
        super().__init__(df)

    id = property(lambda self: self.df[WorkOrderCols.ID.value])
    siteId = property(lambda self: self.df[WorkOrderCols.SITEID.value])
    crewid = property(lambda self: self.df[WorkOrderCols.CREWID.value])
    date = property(lambda self: self.df[WorkOrderCols.DATE.value])
    plannedhrs = property(lambda self: self.df[WorkOrderCols.PLANNEDHOURS.value])
    outdoor = property(lambda self: self.df[WorkOrderCols.OUTDOOR.value])
    reqtxt = property(lambda self: self.df[WorkOrderCols.REQTXT.value])
    wah = property(lambda self: self.df[WorkOrderCols.WAH.value])   
    hm = property(lambda self: self.df[WorkOrderCols.HM.value])  
    tt = property(lambda self: self.df[WorkOrderCols.TT.value])  
    
    