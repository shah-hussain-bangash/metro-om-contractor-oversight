let
    Source = Csv.Document(File.Contents(SnapshotCsvPath), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"incident_id", type text}, {"contractor_id", type text}, {"station", type text},
        {"asset_id", type text}, {"sla_outcome", type text}
    }, "en-US"),
    UtcColumns = {"reported_utc", "snapshot_utc", "assigned_utc",
                  "acknowledgement_due_utc", "acknowledged_utc", "closed_utc"},
    ParseUtc = (value as nullable text) as nullable datetime =>
        if value = null or value = "" then null
        else DateTimeZone.RemoveZone(DateTimeZone.SwitchZone(DateTimeZone.FromText(value, [Culture = "en-US"]), 0)),
    WithTimes = Table.TransformColumns(Typed, List.Transform(UtcColumns, each {_, ParseUtc, type nullable datetime})),
    ParseMinutes = (value as nullable text) as nullable number =>
        if value = null or value = "" then null else Number.FromText(value, "en-US"),
    Result = Table.TransformColumns(WithTimes, {
        {"response_minutes", ParseMinutes, type nullable number},
        {"approved_review_minutes", ParseMinutes, type nullable number}
    })
in
    Result
