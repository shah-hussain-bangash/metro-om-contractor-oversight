(IncidentItems as table, RepairItems as table, SnapshotUtc as datetimezone) as table =>
let
    Cutoff = DateTimeZone.RemoveZone(DateTimeZone.SwitchZone(SnapshotUtc, 0)),
    IncidentFields = {
        "IncidentId", "ContractorId", "Station", "AssetId", "ReportedAtUtc", "AssignedAtUtc",
        "AcknowledgementDueAtUtc", "AcknowledgedAtUtc", "ClosedAtUtc", "RepairRevision"
    },
    RepairFields = {"IncidentId", "RepairRevision", "ReviewStatus", "SubmittedAtUtc", "ReviewedAtUtc"},
    IncidentTimes = {"ReportedAtUtc", "AssignedAtUtc", "AcknowledgementDueAtUtc", "AcknowledgedAtUtc", "ClosedAtUtc"},
    AsUtc = (value as any) as nullable datetime =>
        if value = null then null
        else if Value.Is(value, type datetimezone) then DateTimeZone.RemoveZone(DateTimeZone.SwitchZone(value, 0))
        else if Value.Is(value, type datetime) then value
        else error "Convert SharePoint timestamps to UTC date-time values before building the snapshot.",
    WithUtc = (source as table, names as list) as table =>
        Table.TransformColumns(source, List.Transform(names, each {_, AsUtc, type nullable datetime})),
    IncidentTyped = Table.TransformColumnTypes(
        WithUtc(Table.SelectColumns(IncidentItems, IncidentFields), IncidentTimes),
        {{"IncidentId", type text}, {"RepairRevision", Int64.Type}}
    ),
    Included = Table.SelectRows(IncidentTyped, each
        if [ReportedAtUtc] = null then error "An incident has no report timestamp."
        else [ReportedAtUtc] <= Cutoff
    ),
    UniqueIncidents = if Table.RowCount(Table.Distinct(Included, {"IncidentId"})) = Table.RowCount(Included)
        then Included else error "Duplicate incident IDs in the report snapshot.",
    RepairTyped = Table.TransformColumnTypes(
        WithUtc(Table.SelectColumns(RepairItems, RepairFields), {"SubmittedAtUtc", "ReviewedAtUtc"}),
        {{"IncidentId", type text}, {"RepairRevision", Int64.Type}}
    ),
    Approved = Table.SelectRows(RepairTyped, each [ReviewStatus] = "Approved"),
    Joined = Table.NestedJoin(UniqueIncidents, {"IncidentId", "RepairRevision"},
        Approved, {"IncidentId", "RepairRevision"}, "approved_repair", JoinKind.LeftOuter),
    AtCutoff = (value as nullable datetime) as nullable datetime =>
        if value = null then null else if value <= Cutoff then value else null,
    Metrics = Table.AddColumn(Joined, "snapshot", each
        let
            assigned = AtCutoff([AssignedAtUtc]),
            due = if assigned = null then null else [AcknowledgementDueAtUtc],
            acknowledged = AtCutoff([AcknowledgedAtUtc]),
            closed = AtCutoff([ClosedAtUtc]),
            matches = [approved_repair],
            reviewMinutes =
                if closed = null then null
                else if Table.RowCount(matches) <> 1 then error "Closure requires exactly one approved evidence revision."
                else let row = matches{0} in
                    if row[ReviewedAtUtc] <> closed or row[SubmittedAtUtc] = null
                        or row[SubmittedAtUtc] > closed
                    then error "The approved repair timestamps disagree with the incident closure."
                    else Duration.TotalMinutes(closed - row[SubmittedAtUtc]),
            outcome =
                if assigned = null then
                    if acknowledged <> null then error "Acknowledgement requires an assignment." else "Unassigned"
                else if due = null or due < assigned then error "An assigned incident requires a valid deadline."
                else if acknowledged <> null then
                    if acknowledged < assigned then error "Acknowledgement precedes assignment."
                    else if acknowledged <= due then "On time" else "Late"
                else if Cutoff > due then "Overdue open" else "Pending"
        in [
            contractor_id = if assigned = null then "Unassigned" else [ContractorId],
            snapshot_utc = Cutoff,
            assigned_utc = assigned,
            acknowledgement_due_utc = due,
            acknowledged_utc = acknowledged,
            closed_utc = closed,
            sla_outcome = outcome,
            response_minutes = if acknowledged = null or assigned = null
                then null else Duration.TotalMinutes(acknowledged - assigned),
            approved_review_minutes = reviewMinutes
        ],
        type record
    ),
    Expanded = Table.ExpandRecordColumn(Metrics, "snapshot", {
        "contractor_id", "snapshot_utc", "assigned_utc", "acknowledgement_due_utc", "acknowledged_utc",
        "closed_utc", "sla_outcome", "response_minutes", "approved_review_minutes"
    }),
    Renamed = Table.RenameColumns(Expanded, {
        {"IncidentId", "incident_id"}, {"Station", "station"}, {"AssetId", "asset_id"}, {"ReportedAtUtc", "reported_utc"}
    }),
    Output = Table.SelectColumns(Renamed, {
        "incident_id", "contractor_id", "station", "asset_id", "reported_utc", "snapshot_utc", "assigned_utc",
        "acknowledgement_due_utc", "acknowledged_utc", "closed_utc", "sla_outcome",
        "response_minutes", "approved_review_minutes"
    }),
    Typed = Table.TransformColumnTypes(Output, {
        {"incident_id", type text}, {"contractor_id", type text}, {"station", type text}, {"asset_id", type text},
        {"reported_utc", type datetime}, {"snapshot_utc", type datetime}, {"assigned_utc", type datetime},
        {"acknowledgement_due_utc", type datetime}, {"acknowledged_utc", type datetime}, {"closed_utc", type datetime},
        {"sla_outcome", type text}, {"response_minutes", type number}, {"approved_review_minutes", type number}
    })
in
    Typed
