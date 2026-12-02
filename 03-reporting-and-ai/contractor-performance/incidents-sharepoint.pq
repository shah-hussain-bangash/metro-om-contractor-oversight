let
    Site = SharePoint.Tables(MetroSiteUrl, [Implementation = "2.0", ViewMode = "All"]),
    IncidentItems = Site{[Id = MetroIncidentListId]}[Items],
    RepairItems = Site{[Id = MetroRepairListId]}[Items],
    Snapshot = BuildMetroIncidents(IncidentItems, RepairItems, DateTimeZone.FixedUtcNow())
in
    Snapshot
