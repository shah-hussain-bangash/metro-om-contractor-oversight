# 02B · Power Apps incident form

Build one reporter screen connected to the fictional **Metro Incident Demo** list. It collects the fault title, station, asset and severity. It generates an incident ID, records when the reporter first submits, and creates a record with `Reported` status.

The [field bindings](field-bindings.json) are checked locally against the SharePoint schema. The following formulas are a canvas-app starter. They need to be entered and tested in Microsoft Power Apps with a connected development list.

## 1. Create the screen and controls

1. Create the demo list using [Phase 02A](../sharepoint/README.md), then add it as a SharePoint data source in a blank canvas app.
2. Add a screen named `scrReport` and an Edit form named `frmReport`. Set the form data source to `'Metro Incident Demo'` and the default mode to `FormMode.New`. Add exactly the seven cards in the field bindings. Unlock cards whose properties you need to edit. Keep the SharePoint-generated Severity choice input and its typed update.
3. Use classic text inputs named `txtTitle`, `txtStation`, and `txtAsset` in their matching cards. Keep card labels and required indicators visible. Add buttons `btnSubmit` and `btnNew`, and a label showing the saved reference.
4. Enter the formulas below by matching each control and property. Formulas use English-locale separators. [Connect canvas apps to SharePoint](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/connections/connection-sharepoint-online)

## 2. Connect the cards

| Card property | Power Fx |
| --- | --- |
| `cardTitle.Update` | `Trim(txtTitle.Text)` |
| `cardStation.Update` | `Trim(txtStation.Text)` |
| `cardAsset.Update` | `Trim(txtAsset.Text)` |
| `cardSeverity.Update` | Keep the generated choice-card formula. |
| `cardIncidentId.Update` | `varIncidentId` |
| `cardReportedAt.Update` | `varReportedAt` |
| `cardStatus.Update` | `LookUp(Choices([@'Metro Incident Demo'].Status), Value = "Reported")` |

Hide the three generated cards during normal use. Bind the saved-reference label's `Text` to `varSavedIncidentId` and set its `Visible` property to `!IsBlank(varSavedIncidentId)`. The form and submit button are visible while `IsBlank(varSavedIncidentId)` is true. The new-incident button is visible after confirmation.

## 3. Save and verify the incident

**`scrReport.OnVisible`**

```powerfx
If(
    IsBlank(varIncidentId),
    Set(varIncidentId, "INC-" & Upper(Text(GUID())));
    Set(varSaving, false);
    NewForm(frmReport)
)
```

**`btnSubmit.DisplayMode`**

```powerfx
If(varSaving, DisplayMode.Disabled, DisplayMode.Edit)
```

**`btnSubmit.OnSelect`**

```powerfx
If(
    !varSaving && IsBlank(varSavedIncidentId),
    If(
        IsBlank(Trim(txtTitle.Text)) || IsBlank(Trim(txtStation.Text)) || IsBlank(Trim(txtAsset.Text)),
        Notify("Enter the fault, station and asset.", NotificationType.Error),
        If(IsBlank(varReportedAt), Set(varReportedAt, Now()));
        Set(varSaving, true);
        SubmitForm(frmReport)
    )
)
```

**`frmReport.OnSuccess`**

```powerfx
Set(varSavedIncidentId, frmReport.LastSubmit.IncidentId);
Set(varSaving, false);
Notify("Incident saved", NotificationType.Success)
```

**`frmReport.OnFailure`**

```powerfx
Set(varSaving, false);
Notify(
    "Save was not confirmed. Check the list for " & varIncidentId & " before retrying.",
    NotificationType.Error
)
```

**`btnNew.OnSelect`**

```powerfx
ResetForm(frmReport);
Set(varSavedIncidentId, Blank());
Set(varReportedAt, Blank());
Set(varIncidentId, "INC-" & Upper(Text(GUID())));
NewForm(frmReport)
```

The same attempt keeps its ID and timestamp if the save fails. After an uncertain response, confirm whether that ID exists in SharePoint before resubmitting. Verify how the connected SharePoint field stores and displays the canvas timestamp using a known Dubai-time example. The CSV's UTC fixture values are for the local rehearsal. [Form submit and validation](https://learn.microsoft.com/en-us/power-platform/power-fx/reference/function-form) · [Form result properties](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/controls/control-form-detail)

## 4. Tenant acceptance

| Test | Expected result |
| --- | --- |
| Submit Station A, ESC-01 and a valid severity | SharePoint contains exactly one incident in `Reported` status. The app shows the ID from the saved record. |
| Leave a required field empty or whitespace-only | Show validation feedback. No incident is created. |
| Double-tap submit while a save is pending | The form prevents another submit during that save. Reconcile the list by ID. |
| Save fails or the response is lost | Preserve the attempt ID and show that the save is unconfirmed. Verify the exact ID before retrying. |
| Create another incident after success | The app starts a fresh form with a new ID. The existing record remains intact. |
| Try a user without list permission | The record stays protected by SharePoint permission. |

The next Phase 02 step is dispatcher assignment and the overdue escalation flow.
