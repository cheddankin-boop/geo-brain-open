# GB Data Fusion / Объединение данных

Use two UTF-8 comma-separated CSV files with exact headers:
- assay: sample_id,kind,au,ag
- spatial: sample_id,kind,x,y,z

IDs are strings and leading zeroes are meaningful. Kind is core, channel or grab. Grades are in g/t; blank = missing, <0.2 = left-censored, 0 = measured zero. Coordinates are in metres in one shared CRS; no reprojection is performed. Duplicate IDs within a kind are quarantined on either side, not averaged. Unlinked assays are retained, and orphan spatial rows remain in the saved source. Only linked unique measured grades of one selected sample kind and element enter IDW; grab is never modeled. No substitution for censored grades. UI can import both tables and switch core/channel and Au/Ag; a saved gb-fusion-1 project retains both CSV sources. Previous point preview format remains supported separately. No production data is committed. This is a new limited adapter, not full recovery of the earlier research prototype; XLSX, drill intervals, native Micromine DB, CRS checking and formal composites remain pending.