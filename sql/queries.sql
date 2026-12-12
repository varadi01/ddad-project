SELECT WorkOrderID, SiteName, CrewName, WorkDate, PrecipitationMM, WindMaxKmh
FROM work_orders wo JOIN api_weather w 
ON (wo.WorkDate, wo.SiteID) = (w.WeatherDate, w.SiteID) 
JOIN crews c 
ON wo.CrewID = c.CrewID 
JOIN sites s 
ON w.SiteID = s.SiteID 
WHERE wo.Outdoor = True AND (PrecipitationMM >= 5 OR WindMaxKmh >= 30)
ORDER BY WorkDate, WorkOrderID; 

SELECT CrewName, WorkDate, COUNT(*) AS JobCount, SUM(PLANNEDHOURS) AS TotalHours, DailyCapacityHours
FROM work_orders wo JOIN crews c
ON wo.CrewID = c.CrewID 
GROUP BY CrewName, WorkDate, DailyCapacityHours
ORDER BY WorkDate, CrewName;

SELECT CrewName, WorkDate, SUM(PLANNEDHOURS) AS TotalHours, DailyCapacityHours
FROM work_orders wo JOIN crews c
ON wo.CrewID = c.CrewID
GROUP BY c.CrewName, WorkDate, DailyCapacityHours 
HAVING TotalHours > DailyCapacityHours
ORDER BY WorkDate, CrewName;

WITH count_high_cases AS (
    SELECT CaseID, COUNT(*) AS HighCaseCount
    FROM cases
    WHERE Severity = 'High'
    GROUP BY CaseID
)
SELECT s.SiteName, COUNT(DISTINCT wo.WorkOrderID) AS JobCount, COUNT(DISTINCT c.CaseID) AS CaseCount, COALESCE(SUM(chc.HighCaseCount), 0) AS HighCaseCount
FROM work_orders wo
JOIN sites s ON wo.SiteID = s.SiteID
LEFT JOIN cases c ON c.CaseID = wo.WorkOrderID
LEFT JOIN count_high_cases chc ON chc.CaseID = c.CaseID
GROUP BY s.SiteID, s.SiteName
ORDER BY s.SiteName;


SELECT CrewName, WorkDate, WorkOrderID, PlannedHours, SUM(PlannedHours) OVER (PARTITION BY CrewName ORDER BY WorkDate, WorkOrderID) AS CumulativeHours
FROM work_orders wo
JOIN crews c ON wo.CrewID = c.CrewID
ORDER BY CrewName, WorkDate, WorkOrderID;
